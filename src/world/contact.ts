// Where something stands the ground sees less sky. Under the scooter the patch is baked, under shoes and paws it is a
// formula. Only the soft light is dimmed: the sun has its own shadows.
import { LinearFilter, Vector2, type Texture } from "three/webgpu";
import * as TSL from "three/tsl";
import { pixel } from "../core/family.ts";

const { clamp, dot, exp, float, length, max, mix, positionWorld, smoothstep, texture, uniform, vec2 } = TSL as any;
type N = any;
/** Metres covered by the baked patch: across and along. */
const WIDE = 2.4,
  LONG = 3.6;
/** How much of the light of the sky is left in the darkest place under the scooter. */
const FAINT = 0.27;

class Spot {
  readonly at = uniform(new Vector2(1e6, 0));
  readonly dir = uniform(new Vector2(0, 1));
  readonly y = uniform(0);
  readonly k = uniform(0);
  set(x: number, y: number, z: number, yaw: number, k = 1) {
    this.at.value.set(x, z);
    this.dir.value.set(Math.sin(yaw), Math.cos(yaw));
    this.y.value = y;
    this.k.value = k;
  }
  off() {
    this.k.value = 0;
  }
  /** Left and ahead of whoever stands there, in metres. */
  local(): N {
    const d = positionWorld.xz.sub(this.at),
      f = this.dir;
    return vec2(d.x.mul(f.y).sub(d.y.mul(f.x)), dot(d, f));
  }
  near(): N {
    return smoothstep(0.45, 0.12, positionWorld.y.sub(this.y).abs()).mul(this.k);
  }
}
export class Contact {
  readonly wheels = new Spot();
  /** One for each shoe, where the shoe is: a foot in the air has none, wherever the man himself may be. */ readonly soles = [
    new Spot(),
    new Spot(),
  ] as const;
  readonly paws = new Spot();
  /** Under whoever is already there and does not move: the ginger cat. */ readonly guest = new Spot();
  /** 1 in the open, less where something stands. */
  readonly node: N;
  private map: N;
  constructor() {
    this.map = texture(pixel(255, 255, 255));
    // the bake saw one empty road; between the wheels, the stand and four shoes there is less light than that. Never none: some of it always comes in from the sides, and a road
    // with a black hole in it swallows the tyre that stands there
    const w = this.wheels.local(),
      under = this.map
        .sample(clamp(vec2(w.x.div(WIDE).add(0.5), w.y.div(-LONG).add(0.5)), 0.004, 0.996))
        .r.pow(1.9)
        .mul(1 - FAINT)
        .add(FAINT);
    const blob = (p: N, half: number, r: number, k: number) => {
      const d = length(vec2(p.x, max(p.y.abs().sub(half), 0))).div(r);
      return exp(d.mul(d).negate()).mul(k);
    };
    // where a tyre stands not even a finger of light gets in: without that dark the wheel hovers
    const press = (z: number) => {
        const d = vec2(w.x.div(0.062), max(w.y.sub(z).abs().sub(0.055), 0).div(0.105));
        return float(1).sub(exp(dot(d, d).negate()).mul(0.84));
      },
      held = press(0.667).mul(press(-0.667));
    // the spot is under the ball of the foot, the shoe goes on behind it. What says that it stands is the dark two fingers wide all around, not the haze
    const shoe = (s: Spot) => {
        const f = s.local().add(vec2(0, 0.052)).toVar(),
          near = s.near();
        return float(1)
          .sub(blob(f, 0.092, 0.058, 0.78).mul(near))
          .mul(float(1).sub(blob(f, 0.05, 0.22, 0.26).mul(near)));
      },
      cat = (s: Spot) => {
        const c = s.local();
        return float(1).sub(
          blob(c, 0.13, 0.085, 0.46)
            .add(blob(c, 0.14, 0.2, 0.16))
            .mul(s.near()),
        );
      };
    this.node = mix(1, under.mul(held), this.wheels.near())
      .mul(shoe(this.soles[0]))
      .mul(shoe(this.soles[1]))
      .mul(cat(this.paws))
      .mul(cat(this.guest));
  }
  set picture(t: Texture) {
    t.minFilter = t.magFilter = LinearFilter;
    t.generateMipmaps = false;
    this.map.value = t;
  }
}
