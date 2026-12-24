// The tunnels. They hide the loading of the next place, and the years go by on their walls.
// While the next place loads you ride a loop that never repeats to the eye: the road bends, so you never see its end.
import { BoxGeometry, BufferAttribute, BufferGeometry, CanvasTexture, Color, Group, InstancedMesh, Matrix4, Mesh, MeshBasicNodeMaterial, MeshStandardNodeMaterial, PlaneGeometry, SRGBColorSpace } from "three/webgpu";
import { Fn, positionWorld, uniform, vec3, positionLocal, modelWorldMatrix, cameraViewMatrix, cameraProjectionMatrix, vec4 } from "three/tsl";
import { grey } from "./greybox.ts";

export const MODULE = 12, HALF = 4.4;
/** Sideways bend of everything drawn in the tunnel, and where the bend starts from. */
export const bend = { k: uniform(0), z: uniform(0) };
const bent = Fn(() => { const w = modelWorldMatrix.mul(vec4(positionLocal, 1)).xyz.toVar(); const d = w.z.sub(bend.z).max(0); w.x.addAssign(d.mul(d).mul(bend.k)); return cameraProjectionMatrix.mul(cameraViewMatrix).mul(vec4(w, 1)); });

/** Cross-section: flat road, vertical walls, round vault. */
function shell(len: number) {
  const prof: [number, number][] = [[-HALF, 0], [-HALF, 2.6]];
  for (let i = 1; i < 14; i++) { const a = Math.PI - (Math.PI * i) / 14; prof.push([Math.cos(a) * HALF, 2.6 + Math.sin(a) * 2.9]); }
  prof.push([HALF, 2.6], [HALF, 0]);
  const pos: number[] = [];
  for (let i = 1; i < prof.length; i++) { const [a, b] = [prof[i - 1], prof[i]]; pos.push(a[0], a[1], 0, b[0], b[1], len, b[0], b[1], 0, a[0], a[1], 0, a[0], a[1], len, b[0], b[1], len); }
  pos.push(-HALF, 0, 0, HALF, 0, 0, HALF, 0, len, -HALF, 0, 0, HALF, 0, len, -HALF, 0, len);
  const g = new BufferGeometry(); g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3)); g.computeVertexNormals(); return g;
}

export class TunnelKit {
  private shell = shell(MODULE); private lampGeo = new BoxGeometry(0.5, 0.12, 1.4);
  readonly wall = grey(0x8a8274, 0.06); readonly lamp = new MeshBasicNodeMaterial();
  private wallBent = grey(0x8a8274, 0.06);
  constructor() {
    this.lamp.colorNode = vec3(1, 0.62, 0.28).mul(7);
    const glow = (m: MeshStandardNodeMaterial) => { m.side = 2; m.emissiveNode = Fn(() => { const z = positionWorld.z.div(6).fract().sub(0.5).abs(), h = positionWorld.y.div(5.5).clamp(0, 1); return vec3(1, 0.6, 0.3).mul(h.mul(0.25).add(0.05)).mul(z.mul(1.6).oneMinus().max(0.15)); })(); };
    glow(this.wall); glow(this.wallBent); this.wallBent.vertexNode = bent();
  }
  /** `n` modules along +z from the origin. */
  run(n: number, curved = false) {
    const g = new Group(), m = new Matrix4(), body = new InstancedMesh(this.shell, curved ? this.wallBent : this.wall, n), lampMat = curved ? Object.assign(this.lamp.clone(), { colorNode: this.lamp.colorNode, vertexNode: bent() }) : this.lamp;
    const lamps = new InstancedMesh(this.lampGeo, lampMat, n * 2);
    for (let i = 0; i < n; i++) { body.setMatrixAt(i, m.makeTranslation(0, 0, i * MODULE)); lamps.setMatrixAt(i * 2, m.makeTranslation(0, 5.36, i * MODULE + 3)); lamps.setMatrixAt(i * 2 + 1, m.makeTranslation(0, 5.36, i * MODULE + 9)); }
    body.frustumCulled = lamps.frustumCulled = false; g.add(body, lamps); return g;
  }
}

/** The number on the wall: a lit box like the emergency signs, with an age instead of a phone. */
export function ageSign(n: number, curved: boolean) {
  const c = document.createElement("canvas"); c.width = 256; c.height = 160; const x = c.getContext("2d")!;
  x.fillStyle = "#0c5a3a"; x.fillRect(0, 0, 256, 160); x.strokeStyle = "#eef7ee"; x.lineWidth = 6; x.strokeRect(9, 9, 238, 142);
  x.fillStyle = "#f3fbf3"; x.font = "700 120px 'Helvetica Neue', Arial, sans-serif"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(String(n), 128, 86);
  const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.anisotropy = 8;
  const m = new MeshBasicNodeMaterial({ map: t }); m.color = new Color(1.9, 1.9, 1.9); if (curved) m.vertexNode = bent();
  const g = new Group(), face = new Mesh(new PlaneGeometry(1.5, 0.94), m); g.add(face); return g;
}
