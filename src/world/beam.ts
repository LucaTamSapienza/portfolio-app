// The headlight. A real low beam is not a cone: it is cut flat at the top, has its hot spot well down the road and
// spills to the sides. It is drawn from the road up: first how much light should lie at every distance, then how strong the
// lamp has to be in that direction to put it there. Aimed by hand, the metre in front of the wheel gets ten times the rest.
import { SpotLight, Vector3, type Mesh, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";

const {
  Fn,
  cameraPosition,
  dot,
  exp,
  float,
  log,
  max,
  mix,
  normalWorldGeometry,
  normalize,
  positionWorld,
  sin,
  smoothstep,
  uniform,
  vec3,
} = TSL as any;
/** Metres from the lamp to the road, and metres ahead where most light lies. */
const HIGH = 0.72,
  SPOT = 8.5;

/** The red lamp behind, as a wet road sees it: where it is, and whether it is on. */
const tail = { at: uniform(new Vector3(0, -99, 0)), on: uniform(0) };
/** Whether this point is near enough to see any of it: the rest of the street does not pay. */
export const behind = (): any => tail.on.greaterThan(0).and(positionWorld.sub(tail.at).length().lessThan(4));
/** The red that lies on wet ground under a tail lamp. In the picture of the street upside down the lens is four pixels wide, and lost: here it is worked out.
 *  Water that leans by half the angle between the eye and the lamp shows it; a road leans up and down all the time and hardly sideways, so it is a stripe towards the eye. `lean`: slope of this stone;
 *  `rain` (0 to 1) feeds the stripe much more than the blush: a storm is still daylight, and in daylight a metre of red ground is a neon sign under a scooter. */
export const trail = (lean: any, rain: any): any => {
  const w = positionWorld,
    e = normalize(cameraPosition.sub(w)).toVar(),
    l = tail.at.sub(w).toVar(),
    d = l.length().max(0.05).toVar(),
    h = e.add(l.div(d)).toVar(),
    s = h.xz.div(h.y.max(0.05)),
    a = normalize(e.xz.add(1e-5)).toVar(),
    up = dot(s, a).add(lean.y.mul(2.2)),
    side = s.x.mul(a.y).sub(s.y.mul(a.x)).add(lean.x);
  // and even where it is dry a metre of road blushes under the lens
  const stripe = exp(up.div(0.3).pow(2).negate())
      .mul(
        exp(side.div(0.05).pow(2).negate())
          .mul(0.75)
          .add(exp(side.div(0.15).pow(2).negate()).mul(0.25)),
      )
      .mul(smoothstep(4, 1.5, d)),
    blush = exp(dot(l.xz, l.xz).div(-0.42)).mul(0.9);
  return vec3(1, 0.035, 0.016)
    .mul(stripe.mul(rain.mul(0.026).add(0.012)).add(blush.mul(rain.mul(-0.002).add(0.01))))
    .mul(tail.on);
};

export class Beam extends SpotLight {
  private at = uniform(new Vector3());
  private ahead = uniform(new Vector3(0, 0, 1));
  private left = uniform(new Vector3(1, 0, 0));
  private above = uniform(new Vector3(0, 1, 0));
  private a = new Vector3();
  private of: Object3D | null = null;
  private red: Mesh | null = null;
  private lens = new Vector3();
  constructor() {
    super(0xffffff, 0, 70, 1.45, 1, 2);
    // The engine asks for our picture only inside the camera that would draw the shadow of this lamp, and that one starts half a metre away: nearer than that the bare lamp hit the road, a white blade across it
    this.shadow.camera.near = 0.02;
    this.shadow.camera.updateProjectionMatrix();
    const from = positionWorld.sub(this.at),
      v = normalize(from),
      z = max(dot(v, this.ahead), 0.05),
      h = dot(v, this.left).div(z),
      e = dot(v, this.above).div(z),
      down = max(e.negate(), 0.004),
      d = float(HIGH).div(down).min(60);
    // on the road: slow to come up from under the wheel, slower than it is to die away. A lamp has its limit too, and past the hot spot it is that which rules
    const road = exp(log(d.div(SPOT)).div(1.45).pow(2).negate())
        .mul(d.pow(3))
        .add(
          /* and a little that leaks down to the wheel, as much on every stone: no lamp stops at a line */ d
            .mul(d)
            .add(HIGH * HIGH)
            .pow(1.5)
            .mul(0.1)
            .mul(exp(d.div(-7))),
        )
        .div(840),
      strong = road.mul(0.66).div(road.add(0.66));
    // sideways it fades like a lamp behind ribbed glass, with no edge anywhere: a hand wider than the scooter at the wheel, a lane and a half down there
    const wide = down.mul(1.6).add(0.25),
      side = h.div(wide).pow(2).add(1).pow(-2);
    // ribs of the glass and a reflector that is not new: fingers of light that open from the lamp, and a few paler rungs across them
    const comb = sin(h.mul(19).add(1.3))
      .mul(0.13)
      .add(sin(h.mul(43).add(4.1)).mul(0.09))
      .add(sin(h.mul(97).add(0.6)).mul(0.05))
      .add(sin(log(d).mul(7.3).add(h.mul(2.1))).mul(0.09))
      .add(1);
    // the shutter: nothing above the horizon but what the lens scatters. Its edge is counted in centimetres, not in degrees: on a wall three metres away it was a ruled line, and a lens forty years old never drew one
    const low = e.mul(max(dot(from, this.ahead), 0.3)),
      cut = smoothstep(-0.55, 0.06, low).oneMinus(),
      stray = exp(h.div(0.6).pow(2).negate())
        .mul(exp(e.div(0.42).pow(2).negate()))
        .mul(0.011);
    const picture = vec3(1, 0.86, 0.66).mul(strong.mul(side).mul(comb).mul(cut).add(stray));
    // a pale wall beside the road stands square to the lamp and gave back ten times what the black cobbles do: on whatever stands up a quarter of it arrives
    (this as any).colorNode = Fn(() => picture.mul(mix(float(0.24), float(1), smoothstep(0.25, 0.8, normalWorldGeometry.y))));
  }
  /** `cd` at the hot spot, from a lamp that faces +Z. */
  set(lamp: Object3D | null | undefined, cd: number) {
    this.intensity = lamp ? cd : 0;
    tail.on.value = lamp ? 1 : 0;
    if (!lamp) return;
    lamp.updateWorldMatrix(true, false);
    const e = lamp.matrixWorld.elements,
      a = this.a;
    this.position.setFromMatrixPosition(lamp.matrixWorld).addScaledVector(a.set(e[8], e[9], e[10]).normalize(), 0.06);
    this.at.value.copy(this.position);
    this.ahead.value.copy(a);
    this.target.position.copy(this.position).add(a);
    if (this.of !== lamp) {
      this.of = lamp;
      this.red = null;
      let top: Object3D = lamp;
      while (top.parent && top.parent.type !== "Scene") top = top.parent;
      const found: Mesh[] = [];
      top.traverse((o) => {
        if ([(o as Mesh).material].flat().some((m: any) => m?.name === "light_tail")) found.push(o as Mesh);
      });
      const red = found[0];
      if (red) {
        this.red = red;
        red.geometry.computeBoundingBox();
        red.geometry.boundingBox!.getCenter(this.lens);
      }
    }
    if (this.red) {
      this.red.updateWorldMatrix(true, false);
      tail.at.value.copy(this.lens).applyMatrix4(this.red.matrixWorld);
    } else tail.on.value = 0;
    // in a bend the scooter leans and the shutter with it: its edge would draw a straight line across the road, a few metres away. Only a fifth of the lean is left
    this.left.value.set(e[0], e[1], e[2]);
    this.left.value.y -= (a.y * this.left.value.dot(a) + this.left.value.y) * 0.8;
    this.left.value.addScaledVector(a, -this.left.value.dot(a)).normalize();
    this.above.value.copy(a).cross(this.left.value).normalize();
  }
}
