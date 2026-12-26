// Small things every scene needs: words painted in the world, picking with the pointer, staged views.
import {
  BoxGeometry,
  CanvasTexture,
  Group,
  Mesh,
  Object3D,
  PlaneGeometry,
  Raycaster,
  SRGBColorSpace,
  Vector2,
  Vector3,
  type BufferGeometry,
  type Light,
  type Material,
} from "three/webgpu";
import { lights } from "three/tsl";
import { arrange, clear, solid, type Soft } from "../core/matter.ts";
import { clamp, damp, dampAngle } from "../core/math.ts";
import type { Game } from "../game.ts";
import type { Place } from "../world/place.ts";

export const plain = (c: number, rough = 0.8) => solid({ color: c, rough });
/** A thing with a shape and a material, casting and catching shadows. */
export const thing = (g: BufferGeometry, m: Material, x = 0, y = 0, z = 0) => {
  const o = new Mesh(arrange(g), m);
  o.position.set(x, y, z);
  o.castShadow = !m.transparent;
  o.receiveShadow = true;
  return o;
};
export const block = (w: number, h: number, d: number, c: number, x = 0, y = 0, z = 0) =>
  thing(new BoxGeometry(w, h, d), plain(c), x, y, z);

/** Words as a surface: paper, wall, projected light. */
export function words(
  lines: { text: string; size: number; weight?: number; font?: string; gap?: number }[],
  o: { w: number; h: number; px?: number; ink?: string; paper?: string | null; align?: CanvasTextAlign; pad?: number; glow?: number },
) {
  const c = document.createElement("canvas"),
    px = o.px ?? 256,
    x = c.getContext("2d")!;
  c.width = Math.round(o.w * px);
  c.height = Math.round(o.h * px);
  if (o.paper) {
    x.fillStyle = o.paper;
    x.fillRect(0, 0, c.width, c.height);
  }
  x.fillStyle = o.ink ?? "#fff";
  x.textBaseline = "alphabetic";
  x.textAlign = o.align ?? "left";
  const pad = (o.pad ?? 0.05) * px,
    cx = o.align === "center" ? c.width / 2 : o.align === "right" ? c.width - pad : pad;
  let y = pad;
  for (const l of lines) {
    const s = l.size * px;
    x.font = `${l.weight ?? 600} ${s}px ${l.font ?? "'Helvetica Neue', Helvetica, Arial, sans-serif"}`;
    for (const part of wrapText(x, l.text, c.width - pad * 2)) {
      y += s;
      x.fillText(part, cx, y);
      y += s * 0.18;
    }
    y += (l.gap ?? 0) * px;
  }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 8;
  const look = o.glow ? { map: t, lit: 0, specular: 0, shine: o.glow } : { map: t, rough: 0.85 };
  return thing(new PlaneGeometry(o.w, o.h), o.paper ? solid(look, "paper") : clear(look, "ink"));
}
export function wrapText(x: CanvasRenderingContext2D, text: string, max: number) {
  const out: string[] = [];
  for (const para of text.split("\n")) {
    let line = "";
    for (const w of para.split(" ")) {
      const t = line ? `${line} ${w}` : w;
      if (x.measureText(t).width > max && line) {
        out.push(line);
        line = w;
      } else line = t;
    }
    out.push(line);
  }
  return out;
}

const ray = new Raycaster(),
  ndc = new Vector2();
/** The nearest object with `userData.pick` under the pointer. */
export function under(g: Game, among: Object3D[]) {
  ndc.set(g.input.pointer.nx, g.input.pointer.ny);
  ray.setFromCamera(ndc, g.rig.camera);
  const h = ray.intersectObjects(among, true)[0];
  let o: Object3D | null = h?.object ?? null;
  while (o && !o.userData.pick) o = o.parent;
  return o;
}
export const view = (from: [number, number, number], to: [number, number, number], fov = 45) => ({
  pos: new Vector3(...from),
  look: new Vector3(...to),
  fov,
});
/** A group whose +z looks along `yaw`. */
export const at = (x: number, y: number, z: number, yaw = 0) => {
  const g = new Group();
  g.position.set(x, y, z);
  g.rotation.y = yaw;
  g.updateMatrixWorld();
  return g;
};
export const ease = (k: number) => k * k * (3 - 2 * k);
/** Lamps that only these things feel. A lamp added to the scene is paid by every wall in town, even with the light off. */
export function lamps(g: Game, own: Light[], ...on: Object3D[]) {
  own.forEach((l) => {
    l.visible = false;
  });
  const node = lights([g.air.sun, ...own] as any);
  for (const o of on)
    o.traverse((c) => {
      for (const m of [(c as Mesh).material].flat() as any[]) if (m?.isMeshStandardNodeMaterial) m.lightsNode = node;
    });
  return node;
}
/** The screen is taller than wide: a view is thought again, not cut. */
export const upright = () => innerWidth < innerHeight * 0.8;
/** What the eye sees from inside a room: the room, whoever is in it, the lights and the sky. */
const INDOORS = 6;
/** Nobody sees the street from in there, so the eye stops drawing it. The street itself does not change: it still keeps the sun out,
 *  and comes back in one frame. */
export function indoors(g: Game, place: Place, room: Object3D | null) {
  const eye = g.rig.camera.layers;
  if (!room) {
    eye.set(0);
    return;
  }
  const c = g.rider.cast;
  for (const o of [room, c.luca, c.lulu, ...g.stage.scene.children.filter((o) => o !== place.root && o !== g.rider.root)])
    o.traverse((q) => {
      if (q.layers.isEnabled(0) || (q as Light).isLight) q.layers.enable(INDOORS);
    });
  eye.set(INDOORS);
}
/** Whoever steps into a room takes its light, and gives it back on the way out. */
export function bathe(o: Object3D, soft: Soft | null) {
  o.traverse((c) => {
    if ((c as Mesh).isMesh) {
      if (soft) c.userData.soft = soft;
      else delete c.userData.soft;
    }
  });
}
type Spot3 = [number, number, number];
/** Lulù runs through a few points, jumps on something and sits there. `each` hears where she is at every step. */
export function prowl(
  g: Game,
  o: { from?: Spot3; by: Spot3[]; top?: Spot3; yaw: number; each?: (x: number, y: number, z: number) => void },
) {
  const r = g.rider,
    c = r.cat,
    way = [...o.by];
  let there = false;
  if (!c.out) r.drop(true);
  r.leap = null;
  if (o.from) [c.x, c.y, c.z] = o.from;
  return new Promise<void>((done) => {
    const step = (dt: number) => {
      o.each?.(c.x, c.y, c.z);
      if (r.leap) return;
      if (there) {
        c.pace = damp(c.pace, 0, 12, dt);
        c.sit = Math.min(1, c.sit + dt * 2.2);
        c.yaw = dampAngle(c.yaw, o.yaw, 5, dt);
        if (c.sit >= 1) {
          g.ticks.delete(step);
          done();
        }
        return;
      }
      const [x, y, z] = way[0],
        dx = x - c.x,
        dz = z - c.z,
        d = Math.hypot(dx, dz);
      if (d < 0.14) {
        way.shift();
        if (way.length) return;
        there = true;
        if (o.top) {
          const from = new Vector3(c.x, c.y + r.cast.lift, c.z);
          [c.x, c.y, c.z] = o.top;
          c.pace = 0;
          r.leap = { t: 0, up: false, from, yaw: c.yaw };
          g.sound.bell(0.5);
        }
        return;
      }
      c.sit = Math.max(0, c.sit - dt * 4);
      c.pace = damp(c.pace, way.length > 1 ? 2.9 : clamp(d * 2.4, 0.7, 2.9), 7, dt);
      c.yaw = dampAngle(c.yaw, Math.atan2(dx, dz), 10, dt);
      const s = Math.min(d, c.pace * dt);
      c.x += (dx / d) * s;
      c.z += (dz / d) * s;
      c.y = damp(c.y, y, 10, dt);
      c.step += s;
    };
    g.ticks.add(step);
  });
}
