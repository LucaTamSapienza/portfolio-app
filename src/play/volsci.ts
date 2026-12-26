// Who works in Via dei Volsci: a bakery, a bar and somebody who mends bicycles, each a real room behind its window, and the few
// people who stand about in front. By day the street lights them; when the storm comes the lamps they always had on are what one sees.
import { CanvasTexture, Color, Group, LinearFilter, Matrix3, Mesh, NoColorSpace, PlaneGeometry, RepeatWrapping, SRGBColorSpace, type BufferGeometry, type Object3D, type Vector3 } from "three/webgpu";
import { facing, softAt } from "../actors/lit.ts";
import { clamp, damp, smooth, wrap } from "../core/math.ts";
import { arrange, clear, solid, type Look, type Soft } from "../core/matter.ts";
import type { Game, Play, PlayMaker } from "../game.ts";
import { KERB } from "../world/layout.ts";
import type { Place } from "../world/place.ts";

/** Red is how much of the street a point sees, green how much of the lamps: the models say which point of this picture each vertex reads. */
function ramp() {
  const c = document.createElement("canvas"), x = c.getContext("2d")!, n = 128; c.width = c.height = n; const im = x.createImageData(n, n);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const o = (j * n + i) * 4; im.data[o] = 255 * (1 - (j + 0.5) / n); im.data[o + 1] = 255 * ((i + 0.5) / n) ** 2; im.data[o + 2] = 0; im.data[o + 3] = 255; }
  x.putImageData(im, 0, 0); const t = new CanvasTexture(c); t.colorSpace = NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = LinearFilter; return t;
}
/** Light that leaves a shop and lies down on the pavement: brightest at the door, gone in two metres. */
function pool() {
  const c = document.createElement("canvas"), x = c.getContext("2d")!; c.width = c.height = 64; const im = x.createImageData(64, 64);
  for (let j = 0; j < 64; j++) for (let i = 0; i < 64; i++) { const o = (j * 64 + i) * 4, u = Math.abs((i + 0.5) / 32 - 1), v = /* a plane laid on its back has its last row at the door */ 1 - (j + 0.5) / 64, w = 0.52 + 0.4 * v; im.data[o] = im.data[o + 1] = im.data[o + 2] = 255; im.data[o + 3] = 255 * smooth(w + 0.14, w - 0.22, u) * (1 - v) ** 1.6; }
  x.putImageData(im, 0, 0); const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.flipY = false; return t;
}
/** The other side of the street as a pane gives it back, sixteen metres by twelve: a wall in the sun with the sky on top, or a row of windows. */
function across(houses: boolean) {
  const c = document.createElement("canvas"), x = c.getContext("2d")!; c.width = c.height = 256; const top = houses ? 40 : 158;
  const sky = x.createLinearGradient(0, 0, 0, top); sky.addColorStop(0, "#8fb2d6"); sky.addColorStop(1, "#d3e0ea"); x.fillStyle = sky; x.fillRect(0, 0, 256, top + 2);
  if (houses) { x.fillStyle = "#b98d62"; x.fillRect(0, top, 256, 216); x.fillStyle = "#d8cbb0"; for (const y of [top, 128]) x.fillRect(0, y, 256, 5); for (let i = 0; i < 4; i++) for (const y of [66, 146]) { x.fillStyle = "#d8cbb0"; x.fillRect(i * 64 + 16, y - 4, 32, 56); x.fillStyle = "#39463c"; x.fillRect(i * 64 + 20, y, 24, 46); } }
  else { x.fillStyle = "#c9b48c"; x.fillRect(0, top, 256, 98); ["#d9a441", "#3f7f86", "#b8503a", "#e4d6b4", "#2f4a7a"].forEach((q, i) => { x.fillStyle = q; x.fillRect(i * 52, top + 10, 46, 52); }); }
  x.fillStyle = "#6f6a62"; x.fillRect(0, 238, 256, 18); const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.flipY = false; t.wrapS = RepeatWrapping; t.anisotropy = 4; return t;
}
/** What hangs from the ceiling, and how strong. A bakery is the warmest room of a street. */
const LAMPS: Record<string, [number, number, number, number]> = { forno: [1, 0.62, 0.3, 1.5], bar: [1, 0.56, 0.24, 1.15], bici: [0.86, 1, 0.98, 0.95] };
interface Shop { root: Group; x: number; z: number; bulbs: Matrix3; day: Color; lamp: readonly [number, number, number, number]; glow: Look; panes: Object3D; mirror: Look; face: BufferGeometry | null }

export const neighbours: PlayMaker = (g: Game, place: Place): Play => {
  const l = place.level, at = (l?.info.anchors.shops ?? []) as [string, number, number, number, number][], shops: Shop[] = []; let gone = false, dark = -1; if (!l) return { spots: [] };
  const G = place.ground;
  const small = g.stage.tier.lod === 1, soft = { info: l.info.probes, data: l.probes.map.image.data as Uint32Array }, shade = () => l.light.shade ?? WHITE, first = shade().clone(), softs: [Soft, Matrix3[]][] = [], people: { head: Object3D; now: number; x: number; z: number; body: Object3D; phase: number }[] = [];
  void (async () => {
    const [model, folk] = await Promise.all([g.assets.model("props/shops.glb"), g.assets.model("props/neighbours.glb")]); if (gone) return; const read = ramp(), lie = pool(), views = [across(false), across(true)];
    if (model) for (const [kind, x, y, z, yaw] of at) {
      const room = model.scene.getObjectByName(kind) as Mesh | undefined, pane = model.scene.getObjectByName(`${kind}_glass`) as Mesh | undefined; if (!room) continue;
      const root = new Group(), bulbs = new Matrix3().multiplyScalar(0), day = facing(soft, x + Math.sin(yaw) * 1.2, z + Math.cos(yaw) * 1.2, Math.sin(yaw), Math.cos(yaw)), lamp = LAMPS[kind] ?? LAMPS.bar;
      root.name = `shop_${kind}`; root.position.set(x, y, z); root.rotation.y = yaw; const own = new Mesh(shapeOf(room), solid({ bake: read, bulbs, rough: 0.72, specular: 0.55 }, "shop")); own.name = "shop"; own.receiveShadow = false; own.castShadow = false; root.add(own);
      const panes = new Group(), sheet = clear({ map: views[z > 160 ? 1 : 0], lit: 0, rough: 0.03, specular: 2.2, opacity: 0.2 }, "pane"), face = pane ? shapeOf(pane) : null; if (face) { const w = new Mesh(face, sheet); w.name = "shop_glass"; w.receiveShadow = false; panes.add(w); } root.add(panes);
      // the shop floor is lower than the pavement in front of it, and light that lay level with the first was buried under the second: it lies on the slabs, and ends where they do
      let deep = 0.7; while (deep < 2.1 && G.height(x + Math.sin(yaw) * (deep + 0.05), z + Math.cos(yaw) * (deep + 0.05)) - G.terrain(x, z) > KERB / 2) deep += 0.05;
      const m = clear({ map: lie, color: new Color(lamp[0], lamp[1], lamp[2]), lit: 0, specular: 0, shine: 0, opacity: 0.5 }, "spill"), floor = new Mesh(arrange(new PlaneGeometry(2.6, deep - 0.05).rotateX(-Math.PI / 2)), m); floor.name = "shop_spill"; floor.position.set(0, G.terrain(x, z) + KERB + 0.014 - y, deep / 2 + 0.02); root.add(floor);
      root.updateMatrixWorld(true); place.root.add(root); shops.push({ root, x, z, bulbs, day, lamp, glow: m.userData.look as Look, panes, mirror: sheet.userData.look as Look, face });
    }
    dark = -1; if (folk) crowd(folk.scene);
  })();
  function crowd(from: Object3D) {
    const mat = solid({ rough: 0.92, specular: 0.35 }, "neighbour");
    for (const [name, x, y, z, yaw] of (l!.info.anchors.people ?? []) as [string, number, number, number, number][]) {
      const m = from.getObjectByName(name) as Mesh | undefined, crown = from.getObjectByName(`${name}_head`) as Mesh | undefined; if (!m || !crown) continue;
      const s = softAt(soft, x + Math.sin(yaw) * 0.3, y, z + Math.cos(yaw) * 0.3), body = new Mesh(shapeOf(m), mat), head = new Mesh(shapeOf(crown), mat); softs.push([s, s.at.map((q) => q.clone())]); body.position.set(x, y, z); body.rotation.y = yaw; head.position.copy(crown.position); body.add(head);
      for (const o of [body, head]) { o.name = "neighbour"; o.userData.soft = s; o.receiveShadow = o.castShadow = true; } place.root.add(body); people.push({ head, body, now: 0, x, z, phase: z * 1.7 });
    }
  }
  let t = 0; const c = new Color();
  return {
    spots: [], update(dt) {
      t += dt; const b = g.rider.bike, now = shade(), k = clamp(now.g / Math.max(first.g, 1e-3), 0, 1.4);
      for (const s of shops) { const d = Math.hypot(s.x - b.x, s.z - b.z); s.root.visible = d < (small ? 42 : 95) && Math.sin(s.root.rotation.y) * (b.x - s.x) + Math.cos(s.root.rotation.y) * (b.z - s.z) > -1; s.panes.visible = d < (small ? 24 : 60); if (s.root.visible && s.panes.visible && s.face) reflect(s.face, s.root, g.rig.camera.position); }
      if (Math.abs(k - dark) > 0.004) {
        dark = k; for (const [q, was] of softs) was.forEach((m, j) => { const o = q.at[j].elements; for (let i = 0; i < 9; i++) o[i] = m.elements[i] * (i % 3 === 0 ? now.r / first.r : i % 3 === 1 ? now.g / first.g : now.b / first.b); });
        for (const s of shops) { const e = s.bulbs.elements; c.copy(s.day).multiply(now).multiplyScalar(1.6 / Math.max(first.g, 1e-3)); e[0] = c.r; e[1] = c.g; e[2] = c.b; const lit = LAMP * (1 + 0.6 * smooth(0.95, 0.45, k)); for (let i = 0; i < 3; i++) e[3 + i] = s.lamp[i] * s.lamp[3] * lit; s.mirror.shine = MIRROR * k * s.day.g; s.glow.shine = 0.9 * s.lamp[3] * smooth(0.95, 0.45, k); }
      }
      for (const p of people) {      // a glance at whoever goes by, never more than a neck can do
        const dx = b.x - p.x, dz = b.z - p.z, d = Math.hypot(dx, dz); p.body.visible = d < (small ? 38 : 66); if (!p.body.visible) continue; const want = d < 17 && d > 2 ? clamp(wrap(Math.atan2(dx, dz) - p.body.rotation.y), -0.6, 0.6) * smooth(17, 11, d) * 0.7 : 0; p.now = damp(p.now, want, 2.2, dt); p.head.rotation.y = p.now; p.body.scale.y = 1 + 0.0022 * Math.sin(t * 1.5 + p.phase);
      }
    }, dispose() { gone = true; },
  };
};
/** A flat mirror sends every corner of the pane to one point of the opposite wall, and what lies between two corners follows in a straight line. */
function reflect(face: BufferGeometry, root: Object3D, eye: Vector3) {
  const c = Math.cos(root.rotation.y), s = Math.sin(root.rotation.y), dx = eye.x - root.position.x, dz = eye.z - root.position.z, ex = dx * c - dz * s, ey = eye.y - root.position.y, ez = dx * s + dz * c, p = face.attributes.position, a = face.attributes.uv; if (ez < 0.3) return;
  for (let i = 0; i < p.count; i++) { const k = WIDE / (ez - p.getZ(i)); a.setXY(i, (p.getX(i) + (p.getX(i) - ex) * k) / 16, 1 - (p.getY(i) + (p.getY(i) - ey) * k) / 12); } a.needsUpdate = true;
}
/** From the shop windows to the wall opposite, metres. */
const WIDE = 11, MIRROR = 0.9;
const WHITE = new Color(1, 1, 1), LAMP = 1.05;
const shapeOf = (m: Mesh): BufferGeometry => arrange(m.geometry.clone());
