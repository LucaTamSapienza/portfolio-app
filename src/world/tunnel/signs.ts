// The signs on the wall say an age where real ones say how far the way out is, and whoever runs on them grows up.
import { BoxGeometry, CanvasTexture, Group, Mesh, PlaneGeometry, SRGBColorSpace, type Material } from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { arrange, solid } from "../../core/matter.ts";
import { HALF } from "../bore.ts";

/** They stand out from the wall like the ones that lead to an exit: far enough to clear it where the vault leans in and the road bends (at one metre the wall cut a slice off the 21), high enough to ride under. */
export const SIGN_SIDE = HALF - 1.56,
  SIGN_HEIGHT = 2.78;
const W = 1.62,
  H = 0.81,
  made = new Map<number, Material>();
let shell: Material | null = null;

/** Somebody running to the left, drawn with a thick pen. `k` is how tall they are. */
function runner(x: CanvasRenderingContext2D, cx: number, foot: number, k: number) {
  x.save();
  x.translate(cx, foot);
  x.scale(k, k);
  x.lineCap = x.lineJoin = "round";
  x.strokeStyle = x.fillStyle = "#f4fbf4";
  const line = (w: number, ...p: [number, number][]) => {
    x.lineWidth = w;
    x.beginPath();
    p.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b)));
    x.stroke();
  };
  x.beginPath();
  x.arc(-22, -262, 27, 0, 7);
  x.fill();
  line(50, [-4, -205], [16, -132]);
  line(23, [-16, -212], [-62, -172], [-104, -196]);
  line(23, [4, -210], [58, -178], [48, -126]);
  line(29, [8, -122], [-52, -94], [-46, -16], [-68, -12]);
  line(29, [22, -124], [44, -62], [108, -46], [118, -66]);
  x.restore();
}
export function ageSign(n: number) {
  let m = made.get(n);
  if (!m) {
    const c = document.createElement("canvas");
    c.width = 768;
    c.height = 384;
    const x = c.getContext("2d")!,
      g = x.createLinearGradient(0, 0, 0, 384);
    g.addColorStop(0, "#0c6a43");
    g.addColorStop(0.5, "#0f7a4d");
    g.addColorStop(1, "#0a5c3a");
    x.fillStyle = g;
    x.fillRect(0, 0, 768, 384);
    x.strokeStyle = "#f4fbf4";
    x.lineWidth = 9;
    x.strokeRect(17, 17, 734, 350);
    runner(x, 208, 338, 0.56 + ((n - 12) / 10) * 0.5);
    x.fillStyle = "#f4fbf4";
    x.font = "700 268px 'Helvetica Neue', Helvetica, Arial, sans-serif";
    x.textAlign = "center";
    x.textBaseline = "alphabetic";
    x.fillText(String(n), 548, 286);
    const t = new CanvasTexture(c);
    t.colorSpace = SRGBColorSpace;
    t.anisotropy = 8;
    m = solid({ map: t, lit: 0, specular: 0, shine: 0.95 }, "sign");
    m.userData.shared = true;
    made.set(n, m);
  }
  if (!shell) {
    shell = solid({ color: 0x0b0a09, lit: 0, specular: 0, shine: 1 }, "sign_box");
    shell.userData.shared = true;
  }
  // the box has no front of its own: a millimetre behind the sheet it would fight with it from far away
  const box = new BoxGeometry(W, H, 0.16),
    o = new Group(),
    bar = (y: number) => new BoxGeometry(1.5, 0.045, 0.045).translate(0.87, y, -0.1);
  box.setIndex([...box.index!.array].filter((_, i) => i < 24 || i > 29));
  // two arms bolted to a plate on the wall: without it they seemed to end in the air. As wide as the wall leans in from its foot to its head
  const plate = new BoxGeometry(0.11, 0.7, 0.13).translate(HALF - SIGN_SIDE - 0.045, 0, -0.1);
  o.add(
    new Mesh(arrange(new PlaneGeometry(W, H).translate(0, 0, 0.08)), m),
    new Mesh(arrange(mergeGeometries([box, bar(0.24), bar(-0.24), plate])), shell),
  );
  o.children.forEach((c) => (c.receiveShadow = true));
  return o;
}
