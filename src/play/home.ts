// Home, at dawn. A garage with the light on, and a PC in pieces on the bench. Twelve years old.
import { Group, type Mesh, PointLight, Vector3, type Object3D } from "three/webgpu";
import type { Game, Play, PlayMaker } from "../game.ts";
import type { Place } from "../world/place.ts";
import { at, block, ease, lamps, plain, under, view, words } from "./kit.ts";

interface Part { id: string; node: Object3D; home: Vector3; turn: number; slot: Vector3; slotTurn: number; in: boolean }

/** The garage and its bench. Local axes: +z goes into the house, y 0 is the floor, x along the front. */
function set(place: Place) {
  const b = place.plan.buildings.find((q) => q.id === "home")!, [p, q] = b.poly, yaw = Math.atan2(-(q[1] - p[1]), q[0] - p[0]) , cx = p[0] + (q[0] - p[0]) * 0.5, cz = p[1] + (q[1] - p[1]) * 0.5;
  void yaw; const inward = Math.atan2(b.poly[2][0] - q[0], b.poly[2][1] - q[1]), g = at(cx, place.ground.height(cx - 1, cz), cz, inward);
  const wall = 0xcfc3ae; g.add(block(5, 4.2, 9, wall, -4.35, 2.1, 4.6), block(5, 4.2, 9, wall, 4.35, 2.1, 4.6), block(3.7, 1.5, 9, wall, 0, 3.45, 4.6), block(3.7, 0.1, 6, 0x6d675e, 0, -0.03, 3), block(3.7, 2.7, 0.2, 0xb7ab97, 0, 1.35, 4.4));
  g.add(block(1.9, 0.05, 0.8, 0x8a6b4a, 0, 0.8, 3.8)); for (const x of [-0.85, 0.85]) for (const z of [3.5, 4.1]) g.add(block(0.06, 0.8, 0.06, 0x54402c, x, 0.4, z));
  const lamp = new PointLight(0xffc27a, 9, 9, 1.8); lamp.position.set(0, 2.3, 3.2); lamp.name = "bulb"; g.add(lamp); const bulb = block(0.09, 0.12, 0.09, 0xffe0b0, 0, 2.42, 3.2); (bulb.material as any).emissive.setHex(0xffb870); (bulb.material as any).emissiveIntensity = 8; g.add(bulb);
  return g;
}
export const home: PlayMaker = (g: Game, place: Place): Play => {
  const m = place.plan.markers.home, room = set(place); place.root.add(room);
  const top = 0.825, tower = new Group(); tower.position.set(-0.3, top, 3.92); room.add(tower); tower.add(block(0.46, 0.015, 0.22, 0x2a2b2e, 0, 0.0, 0), block(0.46, 0.46, 0.015, 0x2a2b2e, 0, 0.23, 0.11), block(0.015, 0.46, 0.22, 0x2a2b2e, -0.23, 0.23, 0), block(0.015, 0.46, 0.22, 0x2a2b2e, 0.23, 0.23, 0), block(0.46, 0.015, 0.22, 0x2a2b2e, 0, 0.46, 0));
  const screen = words([{ text: "", size: 0.1 }], { w: 0.5, h: 0.3, paper: "#050608", glow: 1 }); screen.position.set(0.52, top + 0.27, 4.05); screen.rotation.y = Math.PI; room.add(screen, block(0.54, 0.34, 0.03, 0x17181a, 0.52, top + 0.27, 4.07), block(0.06, 0.12, 0.05, 0x17181a, 0.52, top + 0.05, 4.09));
  const P = (id: string, w: number, h: number, d: number, c: number, home: [number, number, number], turn: number, slot: [number, number, number]): Part => { const n = block(w, h, d, c); n.userData.pick = id; n.position.set(...home); n.rotation.y = turn; room.add(n); return { id, node: n, home: new Vector3(...home), turn, slot: new Vector3(slot[0] - 0.3, slot[1] + top, slot[2] + 3.92), slotTurn: 0, in: false }; };
  const parts = [P("board", 0.3, 0.3, 0.02, 0x1f4a3a, [0.02, top + 0.02, 3.62], 0.2, [0.02, 0.27, 0.095]), P("cooler", 0.1, 0.1, 0.09, 0x9aa0a6, [0.34, top + 0.05, 3.6], -0.3, [0, 0.33, 0.04]), P("memory", 0.03, 0.12, 0.03, 0x33507a, [0.52, top + 0.02, 3.56], 0.6, [0.1, 0.33, 0.07]), P("disk", 0.1, 0.02, 0.07, 0x60656b, [0.68, top + 0.012, 3.62], -0.5, [0.17, 0.12, 0.02]), P("graphics", 0.27, 0.05, 0.11, 0x18191c, [-0.75, top + 0.03, 3.6], 0.35, [0.0, 0.19, 0.03]), P("power", 0.15, 0.09, 0.14, 0x3b3d42, [-0.78, top + 0.045, 3.95], 0.1, [-0.13, 0.055, 0.02])];
  parts[0].node.rotation.x = -Math.PI / 2; const flat = new Map(parts.map((p) => [p.id, p.node.rotation.x]));
  let live = false, moving = 0, over: Object3D | null = null, done: (() => void) | null = null; const nodes = parts.map((p) => p.node);
  const place1 = async (p: Part) => {
    if (p.in || !live) return; p.in = true; moving++; const a = p.node.position.clone(), r = p.node.rotation.y, rx = flat.get(p.id)!, mid = a.clone().lerp(p.slot, 0.5).setY(top + 0.55);
    await g.clock.tween(0.55, (k) => { p.node.position.copy(a).multiplyScalar((1 - k) ** 2).addScaledVector(mid, 2 * k * (1 - k)).addScaledVector(p.slot, k * k); p.node.rotation.set(rx * (1 - k), r * (1 - k), 0); });
    g.sound.hit("click", 0.8); moving--; if (parts.every((q) => q.in) && !moving) done?.();
  };
  const next = () => { const p = parts.find((q) => !q.in); if (p) void place1(p); };
  const off = [g.input.on("tap", () => { if (!live) return; const o = under(g, nodes); if (o) void place1(parts.find((q) => q.id === o.userData.pick)!); else if (g.input.touch) next(); }), g.input.on("act", () => live && next())];
  const glow = new PointLight(0x7db4ff, 0, 3, 2); glow.position.set(-0.3, top + 0.35, 3.75); room.add(glow); lamps(g, [glow, room.getObjectByName("bulb") as PointLight], room);
  const world = (x: number, y: number, z: number): [number, number, number] => room.localToWorld(new Vector3(x, y, z)).toArray() as [number, number, number];
  const act = async () => {
    g.rider.dismount(g.journey.world); g.rig.play(view(world(0.05, 1.62, 2.55), world(0, 0.93, 3.9), 40), 2.2); g.hud.say("At 12 I built a gaming PC. On my own."); await g.clock.wait(1.8); live = true; g.hud.hint(g.input.touch ? "" : "E", g.input.touch ? "Tap the parts" : "Put it together");
    await new Promise<void>((r) => { done = r; const stop = g.input.on("back", () => { stop(); r(); }); }); live = false; g.hud.hint(null);
    if (parts.every((p) => p.in)) { await g.clock.wait(0.35); g.sound.hit("switch"); await g.clock.wait(0.4); await g.clock.tween(0.9, (k) => { glow.intensity = 2.2 * k; (screen.material as any).color.setScalar(0.4 + k * 2); }); const s2 = words([{ text: "luca@garage", size: 0.03, weight: 500, font: "Menlo, monospace", gap: 0.02 }, { text: "It works.", size: 0.055, weight: 600, font: "Menlo, monospace" }], { w: 0.5, h: 0.3, paper: "#071019", ink: "#bfe3ff", glow: 2.4, px: 900 }); s2.position.copy(screen.position); s2.position.z -= 0.004; s2.rotation.copy(screen.rotation); room.add(s2); await g.clock.wait(2.6); }
    g.rider.mount(); g.rig.snap(g.rider.subject());
  };
  void plain; void ease;
  return { spots: [{ id: "home", x: m.x, z: m.z, r: 10.5, s: place.route.project(m.x, m.z).s, label: "Go in", act }], update() { if (!live) return; const o = g.input.touch ? null : under(g, nodes); if (o !== over) { for (const n of nodes) ((n as Mesh).material as any).emissive?.setScalar(n === o ? 0.12 : 0); over = o; g.stage.canvas.style.cursor = o ? "pointer" : ""; } }, dispose() { off.forEach((f) => f()); g.stage.canvas.style.cursor = ""; } };
};
