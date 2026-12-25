// The headlight. A real low beam is not a cone: it is cut flat at the top, has its hot spot well down the road and
// spills to the sides. It is drawn from the road up: first how much light should lie at every distance, then how strong the
// lamp has to be in that direction to put it there. Aimed by hand, the metre in front of the wheel gets ten times the rest.
import { SpotLight, Vector3, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";

const { Fn, dot, exp, float, log, max, normalize, positionWorld, sin, smoothstep, uniform, vec3 } = TSL as any;
/** Metres from the lamp to the road, and metres ahead where most light lies. */
const HIGH = 0.72, SPOT = 8.5;

export class Beam extends SpotLight {
  private at = uniform(new Vector3()); private ahead = uniform(new Vector3(0, 0, 1)); private left = uniform(new Vector3(1, 0, 0)); private above = uniform(new Vector3(0, 1, 0)); private a = new Vector3();
  constructor() {
    super(0xffffff, 0, 70, 0.95, 1, 2);
    const from = positionWorld.sub(this.at), v = normalize(from), z = max(dot(v, this.ahead), 0.05), h = dot(v, this.left).div(z), e = dot(v, this.above).div(z), down = max(e.negate(), 0.004), d = float(HIGH).div(down).min(60);
    // on the road: slow to come up from under the wheel, slower than it is to die away. A lamp has its limit too, and past the hot spot it is that which rules
    const road = exp(log(d.div(SPOT)).div(1.45).pow(2).negate()).mul(d.pow(3)).div(840), strong = road.mul(0.86).div(road.add(0.86));
    // sideways it fades like a lamp behind ribbed glass, with no edge anywhere: a hand wider than the scooter at the wheel, a lane and a half down there
    const wide = down.mul(1.6).add(0.25), side = h.div(wide).pow(2).add(1).pow(-2);
    // ribs of the glass and a reflector that is not new: fingers of light that open from the lamp, and a few paler rungs across them
    const comb = sin(h.mul(19).add(1.3)).mul(0.13).add(sin(h.mul(43).add(4.1)).mul(0.09)).add(sin(h.mul(97).add(0.6)).mul(0.05)).add(sin(log(d).mul(7.3).add(h.mul(2.1))).mul(0.09)).add(1);
    // the shutter: nothing above the horizon but what the lens scatters. Its edge is counted in centimetres, not in degrees: on a wall three metres away it was a ruled line, and a lens forty years old never drew one
    const low = e.mul(max(dot(from, this.ahead), 0.3)), cut = smoothstep(-0.55, 0.06, low).oneMinus(), stray = exp(h.div(0.6).pow(2).negate()).mul(exp(e.div(0.42).pow(2).negate())).mul(0.011);
    const picture = vec3(1, 0.86, 0.66).mul(strong.mul(side).mul(comb).mul(cut).add(stray)); (this as any).colorNode = Fn(() => picture);
  }
  /** `cd` at the hot spot, from a lamp that faces +Z. */
  set(lamp: Object3D | null | undefined, cd: number) {
    this.intensity = lamp ? cd : 0; if (!lamp) return;
    lamp.updateWorldMatrix(true, false); const e = lamp.matrixWorld.elements, a = this.a;
    this.position.setFromMatrixPosition(lamp.matrixWorld).addScaledVector(a.set(e[8], e[9], e[10]).normalize(), 0.06); this.at.value.copy(this.position); this.ahead.value.copy(a); this.target.position.copy(this.position).add(a);
    // in a bend the scooter leans and the shutter with it: its edge would draw a straight line across the road, a few metres away. Only a fifth of the lean is left
    this.left.value.set(e[0], e[1], e[2]); this.left.value.y -= (a.y * this.left.value.dot(a) + this.left.value.y) * 0.8; this.left.value.addScaledVector(a, -this.left.value.dot(a)).normalize(); this.above.value.copy(a).cross(this.left.value).normalize();
  }
}
