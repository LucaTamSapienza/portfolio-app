// Minerva at the university, at the blue hour. You ask, and the right books fly out of the water.
import { Group, Mesh, MeshStandardNodeMaterial, PointLight, SphereGeometry, Vector3 } from "three/webgpu";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { damp } from "../core/math.ts";
import { ASK, type Fact } from "../words.ts";
import { asStatic } from "../world/sun.ts";
import { find } from "./library.ts";
import { block, lamps, view, words } from "./kit.ts";

export const minerva: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.ask, s = place.plan.props.find((p) => p.type === "minerva")!, head = new Group(); head.position.set(s.x, s.y, s.z); head.rotation.y = s.yaw; place.root.add(head);
  head.add(block(4.4, 1.4, 3.4, 0x9a9282, 0, 0.7, 0)); const skull = new Mesh(new SphereGeometry(1.75, 32, 24), new MeshStandardNodeMaterial({ color: 0xb9b0a0, roughness: 0.7 })); skull.scale.set(0.85, 1.25, 1); skull.position.y = 3.6; skull.castShadow = true; head.add(skull, block(0.35, 0.8, 0.5, 0xb9b0a0, 0, 3.5, 1.7)); asStatic(head);
  const glow = new PointLight(0xffc98a, 14, 26, 1.5); glow.position.set(s.x, 1.2, s.z - 5); place.root.add(glow); lamps(g, [glow], head); let want = 14; const books: { n: Group; from: Vector3; to: Vector3; t: number; out: boolean }[] = []; const box = document.querySelector<HTMLElement>("#ask")!, form = box.querySelector("form")!, field = box.querySelector("input")!, chips = box.querySelector<HTMLElement>(".chips")!, answer = box.querySelector<HTMLElement>(".answer")!;
  const eye = new Vector3(0, 1.75, 85.2);
  const shelve = () => { for (const b of books) { b.out = true; b.t = 0; b.from.copy(b.n.position); b.to.set(b.from.x * 1.4, -0.4, 108); } };
  const bring = (facts: Fact[]) => facts.forEach((f, i) => {
    const n = new Group(), c = [0x6b2a22, 0x24443a, 0x2b3557][i % 3], cover = words([{ text: f.title, size: 0.06, weight: 700, font: "Georgia, 'Times New Roman', serif" }], { w: 0.42, h: 0.6, px: 700, ink: "#ecd9ae", paper: null, align: "center", pad: 0.07 }); n.add(block(0.46, 0.64, 0.07, c), block(0.43, 0.6, 0.055, 0xe9e0cc, 0.012, 0, 0)); cover.position.z = 0.037; n.add(cover); place.root.add(n);
    const from = new Vector3((i - 1) * 2 + s.x, 0.1, 104 + i * 3), to = new Vector3(eye.x + (i - (facts.length - 1) / 2) * 0.72, eye.y + 0.16, eye.z + 2.15); n.position.copy(from); lamps(g, [glow], n); books.push({ n, from, to, t: -i * 0.22, out: false });
  });
  const ask = (q: string) => {
    q = q.trim(); if (!q) return; field.value = ""; shelve(); const f = find(q); answer.innerHTML = ""; want = f.length ? 30 : 2.5;
    if (!f.length) { answer.textContent = "No source, no answer."; g.sound.hit("thud", 0.5); return; }
    bring(f); g.sound.hit("paper"); f.forEach((x, i) => { g.sound.note([64, 67, 71][i], 0.35, i * 0.22 + 0.5); const p = document.createElement("p"); p.append(x.text + " "); const a = document.createElement(x.url ? "a" : "span"); a.textContent = x.source; if (x.url) { (a as HTMLAnchorElement).href = x.url; if (!x.url.startsWith("mailto")) (a as HTMLAnchorElement).target = "_blank"; (a as HTMLAnchorElement).rel = "noopener"; } a.className = "source"; p.append(a); answer.append(p); });
  };
  const submit = (e: Event) => { e.preventDefault(); ask(field.value); }; let leave: (() => void) | null = null;
  const act = async () => {
    const r = g.rider; r.dismount(g.journey.world); g.rig.play(view([eye.x, eye.y, eye.z], [s.x, 2.7, s.z], 40), 2.4); g.hud.say("I worked on Minerva, the Italian language model. My part was finding the sources."); await g.clock.wait(2.2);
    chips.innerHTML = ""; for (const q of ASK) { const b = document.createElement("button"); b.type = "button"; b.textContent = q; b.onclick = () => ask(q); chips.append(b); } answer.textContent = ""; box.hidden = false; form.addEventListener("submit", submit); if (!g.input.touch) field.focus({ preventScroll: true });
    await new Promise<void>((d) => { leave = d; const x = box.querySelector<HTMLButtonElement>(".leave")!; x.onclick = () => d(); const stop = g.input.on("back", () => { stop(); d(); }); field.onkeydown = (e) => { if (e.key === "Escape") d(); }; });
    box.hidden = true; form.removeEventListener("submit", submit); field.blur(); g.stage.canvas.focus(); shelve(); want = 14; r.mount(); g.rig.snap(r.subject());
  };
  return {
    spots: [{ id: "ask", x: m.x, z: m.z - 4, r: 8, s: place.route.project(m.x, m.z - 6).s, label: "Ask her something", act }], dispose() { box.hidden = true; leave?.(); },
    update(dt) { glow.intensity = damp(glow.intensity, want, 2.5, dt); for (let i = books.length - 1; i >= 0; i--) { const b = books[i]; b.t += dt / (b.out ? 0.9 : 1.5); const k = Math.max(0, Math.min(1, b.t)), e = 1 - (1 - k) ** 3; b.n.position.lerpVectors(b.from, b.to, e); b.n.position.y += Math.sin(k * Math.PI) * (b.out ? 0.8 : 1.9); b.n.rotation.set((1 - e) * 3, Math.PI + (1 - e) * 5, Math.sin(g.clock.t * 1.3 + i) * 0.02); if (b.out && k >= 1) { b.n.removeFromParent(); books.splice(i, 1); } } },
  };
};
