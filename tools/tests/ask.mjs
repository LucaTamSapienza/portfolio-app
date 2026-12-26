// Does Minerva find the right source, and does she stay silent when there is none?
import { find } from "../../src/play/library.ts";
const want = [
  ["What do you do?", "Work"],
  ["What did you do on Minerva?", "Minerva"],
  ["What have you built?", "skill-scanner-bench"],
  ["Who's the cat?", "Lulù"],
  ["Are you the best?", null],
  ["who are you", "Who"],
  ["where do you work", "Work"],
  ["how can I contact you?", "Contacts"],
  ["Are you available for hire?", "Contacts"],
  ["did you go to university?", "Studies"],
  ["tell me about google summer of code", "Google Summer of Code"],
  ["what's the capital of France?", null],
  ["do you like pizza", null],
  ["how old are you", "Who"],
  ["Martes AI", "Martes AI"],
  ["hackathon", "Hackathons"],
  ["what is your thesis about", "Thesis"],
  ["asdf qwer", null],
  ["what is your salary", null],
  ["tell me a joke", null],
  ["what scooter is that", "The scooter"],
];
let bad = 0;
for (const [q, t] of want) {
  const r = find(q),
    ok = t === null ? r.length === 0 : r.some((f) => f.title === t);
  if (!ok) {
    bad++;
    console.log("BAD", q, "->", r.map((f) => f.title).join(", ") || "nothing", "wanted", t ?? "nothing");
  }
}
console.log(`${want.length - bad} of ${want.length} questions right`);
process.exit(bad ? 1 : 0);
