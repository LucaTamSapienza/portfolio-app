// Black cloth in the dark. A street throws back more light than one thinks, and the loose fibres on the edge of a shoulder catch
// it: without them whoever wears navy and carries a black bag is a hole in the picture. Rain makes cloth darker and
// smooth, so the edges that look at the sky begin to shine.
import { Color, type Material, type Mesh, type Object3D } from "three/webgpu";
import { lerp } from "../core/math.ts";
import type { Look } from "../core/matter.ts";

/** fibres: light caught at the edge, dry and soaked. dark: how much colour is left when it is wet. rough, specular: what the water does to its skin. day: from the colour of the model to the one of the cloth, once the sun is on it. night: how much more of the light around, and how much more of the edge, dark cloth needs when there is no sun. lamp: under orange light navy and black turn brown, but an eye remembers what colour they are, and a camera does not. sun: colour, shine and edge of what must stay black at noon and still be seen at night. */
interface Kind { test: RegExp; fibres: [number, number]; dark: number; rough: number; specular: number; day: RGB; night: [number, number]; lamp: RGB; sun?: [number, number, number] }
type RGB = [number, number, number];
const KINDS: Kind[] = [
  { test: /^knit/, fibres: [0.06, 0.11], dark: 0.72, rough: 0.82, specular: 0.7, day: [1, 1, 1], night: [1.8, 2.5], lamp: [0.66, 0.92, 1.6] },
  { test: /^denim/, fibres: [0.05, 0.08], dark: 0.62, rough: 0.7, specular: 0.7, day: [0.42, 0.53, 0.72], night: [0.9, 1.3], lamp: [0.86, 0.98, 1.2] },
  { test: /^(backpack_fabric|strap)/, fibres: [0.05, 0.12], dark: 0.85, rough: 0.74, specular: 0.8, day: [1.2, 1.2, 1.2], night: [1.6, 1.5], lamp: [0.8, 0.96, 1.25], sun: [0.46, 0.5, 0.4] },
  { test: /^(plastic|lining)/, fibres: [0.02, 0.05], dark: 1, rough: 0.6, specular: 1.2, day: [1.3, 1.3, 1.3], night: [1.5, 2], lamp: [0.9, 1, 1.1] },
];

const TONE = new Color();

export class Cloths {
  private all: { look: Look; kind: Kind; rough: number; specular: number; own: Color; dry: Color; near: number; m: Material & { color: Color } }[] = []; private was = -1; private at = -1; private under = -1;
  private seen = new Set<Material>();
  constructor(roots: Object3D[]) { this.add(roots); }
  /** Clothes that arrive later come `toned`: they took their colour from the ones already here. They are looked at from two metres
   *  and under lamps, where so much light on every fold would be satin. */
  add(roots: Object3D[], toned = false) {
    const seen = this.seen; this.was = this.at = -1; for (const r of roots) r.traverse((o) => { for (const m of [(o as Mesh).material].flat() as (Material & { color: Color })[]) {
      const look = m?.userData?.look as Look | undefined, kind = look && KINDS.find((k) => k.test.test(m.name)); if (!look || !kind || seen.has(m)) continue; seen.add(m);
      if (!toned) m.color.multiply(new Color(...kind.day)); this.all.push({ look, kind, m, rough: look.rough ?? 1, specular: look.specular ?? 1, own: look.fuzz?.clone() ?? new Color(0, 0, 0), dry: (m.userData.dry = m.color.clone()), near: toned ? 0.4 : 1 }); look.fuzz = new Color();
    } });
  }
  /** `wet`: 0 dry, 1 soaked. `dark`: 0 in the sun, 1 at night or under the storm: that is when an edge of light tells a shoulder from the road. */
  set(wet: number, dark: number, lamps = dark) {
    if (Math.abs(wet - this.was) < 0.004 && Math.abs(dark - this.at) < 0.004 && lamps === this.under) return; this.was = wet; this.at = dark; this.under = lamps;
    for (const c of this.all) {
      const [ink, skin, rim] = c.kind.sun?.map((v) => lerp(v, 1, dark)) ?? [1, 1, 1];
      const f = lerp(c.kind.fibres[0], c.kind.fibres[1], wet) * lerp(0.35, 1, dark) * c.near * rim; c.look.fuzz!.setRGB(c.own.r + f, c.own.g + f, c.own.b + f).multiplyScalar(lerp(1, c.kind.night[1], dark));
      c.look.rough = c.rough * lerp(1, c.kind.rough, wet); c.look.specular = lerp(c.specular, c.kind.specular, wet) * skin; c.m.color.copy(c.dry).multiplyScalar(lerp(1, c.kind.dark, wet) * ink); for (const q of [c.m.color, c.look.fuzz!]) q.multiply(TONE.setRGB(lerp(1, c.kind.lamp[0], lamps), lerp(1, c.kind.lamp[1], lamps), lerp(1, c.kind.lamp[2], lamps))); c.look.card = lerp(1, c.kind.night[0], dark);
    }
  }
}
