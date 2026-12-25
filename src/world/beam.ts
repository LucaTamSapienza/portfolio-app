// The headlight. A real low beam is not a cone: it is cut flat at the top, has its hot spot far down the road and
// spills to the sides, so the metres right in front of the wheel stay darker than the ones you are about to reach.
import { SpotLight, Vector3, type Object3D } from "three/webgpu";
import * as TSL from "three/tsl";

const { Fn, dot, exp, max, normalize, positionWorld, smoothstep, uniform, vec3 } = TSL as any;

export class Beam extends SpotLight {
  private at = uniform(new Vector3()); private ahead = uniform(new Vector3(0, 0, 1)); private left = uniform(new Vector3(1, 0, 0)); private above = uniform(new Vector3(0, 1, 0)); private a = new Vector3();
  constructor() {
    super(0xffffff, 0, 70, 0.95, 1, 2);
    const v = normalize(positionWorld.sub(this.at)), z = max(dot(v, this.ahead), 0.05), h = dot(v, this.left).div(z), e = dot(v, this.above).div(z), bell = (x: any, w: number) => exp(x.div(w).pow(2).negate());
    const hot = bell(h, 0.16).mul(bell(e.add(0.074), 0.045)), wide = bell(h, 0.44).mul(bell(e.add(0.14), 0.15)).mul(0.13), near = bell(h, 0.62).mul(bell(e.add(0.36), 0.34)).mul(0.05);
    // the shutter: nothing above the horizon but what the lens scatters
    const cut = smoothstep(-0.055, -0.006, e).oneMinus(), stray = bell(h, 0.5).mul(bell(e, 0.3)).mul(0.006);
    const picture = vec3(1, 0.86, 0.66).mul(hot.add(wide).add(near).mul(cut).add(stray)); (this as any).colorNode = Fn(() => picture);
  }
  /** `cd` at the hot spot, from a lamp that faces +Z. */
  set(lamp: Object3D | null | undefined, cd: number) {
    this.intensity = lamp ? cd : 0; if (!lamp) return;
    lamp.updateWorldMatrix(true, false); const e = lamp.matrixWorld.elements, a = this.a;
    this.position.setFromMatrixPosition(lamp.matrixWorld).addScaledVector(a.set(e[8], e[9], e[10]).normalize(), 0.06); this.at.value.copy(this.position); this.ahead.value.copy(a); this.target.position.copy(this.position).add(a);
    this.left.value.set(e[0], e[1], e[2]).normalize(); this.above.value.copy(a).cross(this.left.value).normalize();
  }
}
