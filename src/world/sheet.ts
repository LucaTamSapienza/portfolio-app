// A car that nobody has driven since spring, under its sheet: thin polyester with an elastic in the hem. The cloth is real, as far
// as cloth on a computer goes: tools/blender/furniture/carcover.py sews it to measure and drops it on the car.
import { MeshStandardMaterial, type BufferGeometry, type Material } from "three/webgpu";
import { CRUMPLE, crumple } from "./patina.ts";

interface Piece {
  geo: BufferGeometry;
  src: Material;
}
/** `car` under `cloth`. `tyres` = where its wheels are: how far to the side, front, back. `light`: for a phone, no wheels under the hem. */
export function sheet(car: Piece[], cloth: Piece[], tyres: readonly number[], radius: number, light: boolean): Piece[] {
  // it has been folded in a boot for years: the small creases are in a picture, on few points they would stretch into hair
  const src = new MeshStandardMaterial({ name: "sheet", roughness: 0.62, normalMap: light ? null : crumple() });
  src.normalScale.setScalar(1 / CRUMPLE);
  const out: Piece[] = cloth.map(({ geo }) => ({ geo, src }));
  if (light) return out;
  // the hem stops above the road: under it there are still four tyres, and nothing else that catches the light
  const atlas = car.find((q) => q.src.name === "atlas");
  if (!atlas) return out;
  const p = atlas.geo.attributes.position,
    I = atlas.geo.index!,
    keep: number[] = [];
  const wheel = (i: number) =>
    Math.abs(p.getX(i)) > tyres[0] - 0.115 &&
    Math.hypot(p.getZ(i) - (p.getZ(i) > 0 ? tyres[1] : tyres[2]), p.getY(i) - radius) < radius + 0.016;
  for (let i = 0; i < I.count; i += 3) {
    const t = [I.getX(i), I.getX(i + 1), I.getX(i + 2)];
    if (t.every(wheel)) keep.push(...t);
  }
  if (keep.length) {
    const w = atlas.geo.clone(),
      q = w.attributes.position;
    for (const i of new Set(keep)) q.setX(i, q.getX(i) - Math.sign(q.getX(i)) * 0.035);
    /* the hem goes over them, not through them */ w.setIndex(keep);
    w.userData.arranged = true;
    out.push({ geo: w, src: atlas.src });
  }
  return out;
}
