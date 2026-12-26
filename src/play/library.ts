// Finding the right source for a question. Small, honest and entirely in the page: words, weights, and a threshold.
import { FACTS, type Fact } from "../words.ts";

const STOP = new Set(
  "what go went get a an the is are was were do does did you your yours i me my of to in on at for and or it its this that with have has had be been can could would should will what's whats who's whos how's im i'm s t about tell any some there available".split(
    " ",
  ),
);
const SAME: Record<string, string> = {
  job: "work",
  profession: "work",
  working: "work",
  works: "work",
  living: "work",
  employer: "company",
  projects: "project",
  built: "build",
  building: "build",
  made: "build",
  make: "build",
  studied: "study",
  studies: "study",
  studying: "study",
  degree: "study",
  university: "study",
  school: "study",
  email: "contact",
  mail: "contact",
  reach: "contact",
  hire: "contact",
  write: "contact",
  kitty: "cat",
  lulù: "lulu",
  motorbike: "scooter",
  moped: "scooter",
  vespa: "scooter",
  bike: "scooter",
  llm: "model",
  models: "model",
  llms: "model",
  hackathons: "hackathon",
  sources: "source",
  prs: "pull",
  contributions: "contribution",
  old: "age",
  born: "rome",
};
const stem = (w: string) => SAME[w] ?? w.replace(/(ing|ed|es|s)$/, (m) => (w.length - m.length > 3 ? "" : m));
export const tokens = (t: string) =>
  t
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .split(/[^a-z0-9]+/)
    .filter((w) => w && !STOP.has(w))
    .map((w) => SAME[w] ?? stem(w));

const docs = FACTS.map((f) => {
  const n = new Map<string, number>();
  for (const [text, k] of [
    [f.keys, 1],
    [f.title, 2.5],
    [f.text, 0.6],
  ] as const)
    for (const w of new Set(tokens(text))) n.set(w, (n.get(w) ?? 0) + k);
  return { f, n };
});
const df = new Map<string, number>();
for (const d of docs) for (const w of d.n.keys()) df.set(w, (df.get(w) ?? 0) + 1);
/** The best facts for a question, best first. Empty means there is no source, and then there is no answer. */
export function find(q: string, max = 3): Fact[] {
  const w = [...new Set(tokens(q))];
  if (!w.length) return /what.*do/i.test(q) ? [FACTS[1], FACTS[2]] : /who|you|yourself/i.test(q) ? [FACTS[0]] : [];
  const idf = (x: string) => Math.log(1 + docs.length / (df.get(x) ?? 0.5)),
    known = w.filter((x) => df.has(x));
  if (!known.length) return [];
  const cover = known.reduce((s, x) => s + idf(x), 0) / w.reduce((s, x) => s + idf(x), 0);
  if (cover < 0.45) return [];
  const r = docs
    .map((d) => ({
      f: d.f,
      s: known.reduce((s, x) => {
        const t = d.n.get(x) ?? 0;
        return s + (idf(x) * t * 2.2) / (t + 1.2);
      }, 0),
    }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s);
  return r
    .filter((x) => x.s > r[0].s * 0.55)
    .slice(0, max)
    .map((x) => x.f);
}
