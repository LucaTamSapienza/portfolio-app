// The signs on the wall say an age where real ones say how far the way out is, and whoever runs on them grows up.
import { BoxGeometry, CanvasTexture, Group, Mesh, PlaneGeometry, SRGBColorSpace, type Material } from "three/webgpu";
import { arrange, solid } from "../../core/matter.ts";
import { HALF } from "../bore.ts";

/** They stand out from the wall like the ones that lead to an exit: far enough to clear it, high enough to ride under. */
export const SIGN_SIDE = HALF - 1.06, SIGN_HEIGHT = 2.78;
const W = 1.86, H = 0.93, made = new Map<number, Material>(); let shell: Material | null = null;

/** Somebody running to the left, drawn with a thick pen. `k` is how tall they are. */
function runner(x: CanvasRenderingContext2D, cx: number, foot: number, k: number) {
  x.save(); x.translate(cx, foot); x.scale(k, k); x.lineCap = x.lineJoin = "round"; x.strokeStyle = x.fillStyle = "#f4fbf4";
  const line = (w: number, ...p: [number, number][]) => { x.lineWidth = w; x.beginPath(); p.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b))); x.stroke(); };
  x.beginPath(); x.arc(-22, -262, 27, 0, 7); x.fill();
  line(50, [-4, -205], [16, -132]); line(23, [-16, -212], [-62, -172], [-104, -196]); line(23, [4, -210], [58, -178], [48, -126]);
  line(29, [8, -122], [-52, -94], [-46, -16], [-68, -12]); line(29, [22, -124], [44, -62], [108, -46], [118, -66]); x.restore();
}
export function ageSign(n: number) {
  let m = made.get(n);
  if (!m) {
    const c = document.createElement("canvas"); c.width = 768; c.height = 384; const x = c.getContext("2d")!, g = x.createLinearGradient(0, 0, 0, 384);
    g.addColorStop(0, "#0c6a43"); g.addColorStop(0.5, "#0f7a4d"); g.addColorStop(1, "#0a5c3a"); x.fillStyle = g; x.fillRect(0, 0, 768, 384); x.strokeStyle = "#f4fbf4"; x.lineWidth = 9; x.strokeRect(17, 17, 734, 350);
    runner(x, 208, 338, 0.56 + ((n - 12) / 10) * 0.5);
    x.fillStyle = "#f4fbf4"; x.font = "700 268px 'Helvetica Neue', Helvetica, Arial, sans-serif"; x.textAlign = "center"; x.textBaseline = "alphabetic"; x.fillText(String(n), 548, 286);
    const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8; m = solid({ map: t, lit: 0, specular: 0, shine: 0.95 }, "sign"); m.userData.shared = true; made.set(n, m);
  }
  if (!shell) { shell = solid({ color: 0x0b0a09, lit: 0, specular: 0, shine: 1 }, "sign_box"); shell.userData.shared = true; }
  const o = new Group(), f = new Mesh(arrange(new PlaneGeometry(W, H)), m); f.position.z = 0.081; o.add(f, new Mesh(arrange(new BoxGeometry(W + 0.07, H + 0.07, 0.16)), shell)); o.children.forEach((c) => (c.receiveShadow = true)); return o;
}
