// Small things every scene needs: words painted in the world, picking with the pointer, staged views.
import { BoxGeometry, CanvasTexture, Color, Group, Mesh, MeshBasicNodeMaterial, MeshStandardNodeMaterial, Object3D, PlaneGeometry, Raycaster, SRGBColorSpace, Vector2, Vector3, type Light } from "three/webgpu";
import { lights } from "three/tsl";
import type { Game } from "../game.ts";

export const plain = (c: number, rough = 0.8) => new MeshStandardNodeMaterial({ color: c, roughness: rough });
export const block = (w: number, h: number, d: number, c: number, x = 0, y = 0, z = 0) => { const m = new Mesh(new BoxGeometry(w, h, d), plain(c)); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; };

/** Words as a surface: paper, wall, projected light. */
export function words(lines: { text: string; size: number; weight?: number; font?: string; gap?: number }[], o: { w: number; h: number; px?: number; ink?: string; paper?: string | null; align?: CanvasTextAlign; pad?: number; glow?: number }) {
  const c = document.createElement("canvas"), px = o.px ?? 256, x = c.getContext("2d")!; c.width = Math.round(o.w * px); c.height = Math.round(o.h * px); if (o.paper) { x.fillStyle = o.paper; x.fillRect(0, 0, c.width, c.height); }
  x.fillStyle = o.ink ?? "#fff"; x.textBaseline = "alphabetic"; x.textAlign = o.align ?? "left"; const pad = (o.pad ?? 0.05) * px, cx = o.align === "center" ? c.width / 2 : o.align === "right" ? c.width - pad : pad; let y = pad;
  for (const l of lines) { const s = l.size * px; x.font = `${l.weight ?? 600} ${s}px ${l.font ?? "'Helvetica Neue', Helvetica, Arial, sans-serif"}`; for (const part of wrapText(x, l.text, c.width - pad * 2)) { y += s; x.fillText(part, cx, y); y += s * 0.18; } y += (l.gap ?? 0) * px; }
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8;
  const m = o.glow ? new MeshBasicNodeMaterial({ map: t, transparent: !o.paper, depthWrite: !!o.paper }) : new MeshStandardNodeMaterial({ map: t, transparent: !o.paper, roughness: 0.85, depthWrite: !!o.paper }); if (o.glow) (m as MeshBasicNodeMaterial).color = new Color().setScalar(o.glow);
  const mesh = new Mesh(new PlaneGeometry(o.w, o.h), m); mesh.receiveShadow = true; return mesh;
}
export function wrapText(x: CanvasRenderingContext2D, text: string, max: number) { const out: string[] = []; for (const para of text.split("\n")) { let line = ""; for (const w of para.split(" ")) { const t = line ? `${line} ${w}` : w; if (x.measureText(t).width > max && line) { out.push(line); line = w; } else line = t; } out.push(line); } return out; }

const ray = new Raycaster(), ndc = new Vector2();
/** The nearest object with `userData.pick` under the pointer. */
export function under(g: Game, among: Object3D[]) { ndc.set(g.input.pointer.nx, g.input.pointer.ny); ray.setFromCamera(ndc, g.rig.camera); const h = ray.intersectObjects(among, true)[0]; let o: Object3D | null = h?.object ?? null; while (o && !o.userData.pick) o = o.parent; return o; }
export const view = (from: [number, number, number], to: [number, number, number], fov = 45) => ({ pos: new Vector3(...from), look: new Vector3(...to), fov });
/** A group whose +z looks along `yaw`. */
export const at = (x: number, y: number, z: number, yaw = 0) => { const g = new Group(); g.position.set(x, y, z); g.rotation.y = yaw; g.updateMatrixWorld(); return g; };
export const ease = (k: number) => k * k * (3 - 2 * k);
/** Lamps that only these things feel. A lamp added to the scene is paid by every wall in town, even with the light off. */
export function lamps(g: Game, own: Light[], ...on: Object3D[]) {
  own.forEach((l) => { l.visible = false; }); const node = lights([g.air.sun, g.air.fill, ...own] as any);
  for (const o of on) o.traverse((c) => { for (const m of [(c as Mesh).material].flat() as any[]) if (m?.isMeshStandardNodeMaterial) m.lightsNode = node; }); return node;
}
