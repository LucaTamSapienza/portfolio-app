// The street upside down: what puddles, wet cobbles and the basin show. The place is drawn a second time from below the
// ground, only while there is something wet to look at.
import {
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  MeshBasicNodeMaterial,
  PerspectiveCamera,
  Plane,
  QuadMesh,
  RenderTarget,
  Vector2,
  Vector3,
  Vector4,
  WebGPUCoordinateSystem,
} from "three/webgpu";
import * as TSL from "three/tsl";
import type { Stage } from "../core/stage.ts";
import { DRY, MIRRORED, MOVING } from "./sun.ts";

const {
  Fn,
  If,
  cameraPosition,
  clamp,
  float,
  fract,
  dot,
  interleavedGradientNoise,
  length,
  log2,
  luminance,
  max,
  min,
  mix,
  positionWorld,
  screenCoordinate,
  screenSize,
  screenUV,
  sin,
  smoothstep,
  texture,
  time,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
} = TSL as any;
type N = any;
/** The ground looks at one sheet with two pictures: the street upside down, and under it the same street smeared by a wet road. */
const CUT = 0.8,
  TAPS = 60,
  REACH = 0.46;
/** A lamp held down to `most` keeps its colour. Cut one channel at a time, an amber bulb came back from the road yellow and green. */
/** The lens of a floodlight is more than half a number can hold: infinity times nothing is a black square in the road. */
const lid = (c: N, most: number): N => {
  const q = c.max(0).min(4096).toVar();
  return q.mul(float(most).div(max(max(q.r, q.g), max(q.b, most))));
};

export class Mirror {
  readonly target: RenderTarget;
  /** 1 while the picture is fresh. */
  readonly on = uniform(0);
  /** 1 in a dry night, 0 under the rain, when there is more sky than lamps in the water. */
  readonly dusk = uniform(1);
  /** Height of the water. */
  y = 0;
  private level = uniform(0);
  private cam = new PerspectiveCamera();
  private map: N;
  private size = new Vector2();
  private plane = new Plane();
  private clip = new Vector4();
  private q = new Vector4();
  private at = new Vector3();
  private up = new Vector3(0, 1, 0);
  private to = new Vector3();
  private rot = new Matrix4();
  private sheet: RenderTarget;
  private smear: QuadMesh;
  constructor(
    readonly stage: Stage,
    public scale: number,
  ) {
    this.target = stage.sheet(4, 4, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter });
    this.cam.layers.set(stage.tier.lod === 1 ? DRY : MIRRORED);
    if (stage.tier.lod === 1) this.cam.layers.enable(MOVING);
    this.cam.matrixAutoUpdate = true;
    this.sheet = new RenderTarget(4, 4, {
      type: HalfFloatType,
      depthBuffer: false,
      generateMipmaps: true,
      minFilter: LinearMipmapLinearFilter,
      magFilter: LinearFilter,
    });
    this.map = texture(this.sheet.texture);
    // on a road that is only damp a lamp is not a spot but a streak that comes all the way to the feet of who looks: low light spreads up and down, hardly sideways.
    // Drawn here once with many looks, or every stone would have to look for the lamp by itself, and find it one time in ten
    const m = new MeshBasicNodeMaterial(),
      src = texture(this.target.textures[0]),
      at = uv() as N;
    m.name = "smear";
    const smeared = (): N => {
      const y = at.y.sub(CUT).div(1 - CUT),
        turn = interleavedGradientNoise(screenCoordinate.xy).toVar(),
        dice = turn.sub(0.5).mul(1 / TAPS);
      let sum: N = vec3(0),
        all = 0;
      for (let i = 0; i < TAPS; i++) {
        const k = ((i + 0.5) / TAPS) * 2 - 1,
          d = Math.sign(k) * Math.abs(k) ** 1.6,
          w = Math.exp(-Math.abs(d) * 3.4) * (0.35 + Math.abs(k) ** 0.6);
        all += w;
        sum = sum.add(
          lid(
            src
              .sample(
                vec2(
                  at.x.add(
                    fract(turn.mul(5).add(i * 0.618))
                      .sub(0.5)
                      .mul(0.004 + Math.abs(d) * 0.075),
                  ),
                  clamp(
                    y.add(
                      dice
                        .mul(3.2 * Math.abs(k) ** 0.6)
                        .add(d)
                        .mul(REACH),
                    ),
                    0.004,
                    0.996,
                  ),
                ),
              )
              .level(1.6 + Math.abs(d) * 2.6).rgb,
            9,
          ).mul(w),
        );
      }
      return sum.div(all);
    };
    // a real fork: four fifths of the sheet are a plain copy, and sixty looks for each of those pixels were thrown away
    (m as any).fragmentNode = Fn(() => {
      const c = vec3(0).toVar();
      If(at.y.lessThan(CUT), () => {
        c.assign(
          src
            .sample(vec2(at.x, at.y.div(CUT)))
            .level(0)
            .rgb.max(0)
            .min(4096),
        );
      }).Else(() => {
        c.assign(smeared());
      });
      return vec4(c, 1);
    })();
    this.smear = new QuadMesh(m);
  }

  /** Is this point low enough to be on the water, or a kerb above it? */
  get reach(): N {
    return this.on.greaterThan(0.5).and(positionWorld.y.sub(this.level).abs().lessThan(0.5));
  }

  /** From 0 to 1: how far this point is from the height at which the picture is true. */
  get off(): N {
    return smoothstep(0.12, 0.5, positionWorld.y.sub(this.level).abs());
  }

  /** Light that comes back from a wet surface: `slope` is how much the water leans in x and z, `rough` smears it towards the eye as real roads do. */
  see(slope: N, rough: N, /** Still water has no dust to take the colour out of what it shows. */ pure: N = float(0)): N {
    // no water in a street is a sheet of glass: the air moves it a little, and the corner of a house never comes back as a straight line
    const g = positionWorld.xz.toVar(),
      t = time.mul(0.7),
      breath = vec2(
        sin(
          g.y
            .mul(5.3)
            .add(sin(g.x.mul(3.3).add(t)).mul(1.7))
            .add(t),
        ).add(sin(g.y.mul(23).sub(g.x.mul(14.3)).add(t.mul(1.9))).mul(pure.oneMinus().mul(0.7))),
        sin(g.x.mul(9.7).add(g.y.mul(2.9)).sub(t)),
      ).mul(0.0013);
    const far = length(cameraPosition.sub(positionWorld)),
      free = vec2(screenUV.x, screenUV.y.oneMinus())
        .add(slope.add(breath).mul(clamp(float(9).div(far.add(3)), 0.15, 1.4)))
        .toVar(),
      at = clamp(free, 0.003, 0.997).toVar(),
      r = rough.mul(rough),
      level = clamp(log2(max(r.mul(screenSize.y).mul(this.scale * 0.06), 1)), 0, 3);
    const clear = this.map.sample(vec2(at.x, at.y.mul(CUT).min(CUT - 0.012))).level(level).rgb,
      streak = this.map
        .sample(
          vec2(
            at.x,
            at.y
              .mul(1 - CUT)
              .add(CUT)
              .clamp(CUT + 0.01, 0.99),
          ),
        )
        .level(1).rgb; // read one step softer than it was drawn: its grain came back from the road as a zip of white squares
    // a mirror is true at its own height only: up a slope it would show things where they are not
    // past the edge of the picture there is nothing to show: over a hundred pixels the image goes soft and becomes the glow of that side of the street
    const rim = max(smoothstep(0.075, 0, min(at.x, at.x.oneMinus())), smoothstep(0.93, 1, at.y));
    // puddles too: water in a street carries dust, and a hollow under a pine is dark, not a hole. And stone takes the edge off the blue of the evening: only lamps keep all of their colour
    // A lamp that has half left the picture would leave its streak behind, cut with a knife along the edge: there no light is much stronger than the road
    const side = smoothstep(0.06, 0.004, min(at.x, at.x.oneMinus())),
      all = mix(
        lid(clear, 7),
        mix(streak, streak.div(luminance(streak).mul(3).add(1)), side),
        max(smoothstep(0.02, 0.3, r), rim).max(0.3),
      ).toVar(),
      l = luminance(all);
    // A bulb is white where it burns and gold in everything it lights: what the stones hold of it is the gold. And a wall lit by lamps lies on a wet square as far as one can throw a coin
    const warm = all.r.sub(all.b).div(all.r.max(1e-3)).clamp(0, 1).toVar(),
      gold = smoothstep(0.08, 0.4, warm).mul(this.dusk).mul(pure.oneMinus()).toVar();
    return mix(vec3(l), all, max(smoothstep(0.25, 1.6, l).mul(0.42).add(0.58).add(gold.mul(0.62)), pure))
      .max(0)
      .mul(gold.mul(1.1).add(1))
      .mul(this.on)
      .mul(smoothstep(0.5, 0.12, positionWorld.y.sub(this.level).abs()));
  }

  /** Draws the reflected world. Call it before the picture, with the camera already in place. */
  render(camera: PerspectiveCamera) {
    const r = this.stage.renderer,
      c = this.cam,
      h = this.y;
    r.getDrawingBufferSize(this.size);
    const w = Math.max(2, Math.round(this.size.x * this.scale)),
      t = Math.max(2, Math.round(this.size.y * this.scale));
    if (this.target.width !== w || this.target.height !== t) {
      this.target.setSize(w, t);
      this.sheet.setSize(w, Math.round(t / CUT));
    }
    if (camera.position.y < h + 0.05) {
      this.on.value = 0;
      return;
    }
    this.level.value = h;
    const flip = (v: Vector3) => v.setY(2 * h - v.y);
    this.rot.extractRotation(camera.matrixWorld);
    this.at.setFromMatrixPosition(camera.matrixWorld);
    this.to.set(0, 0, -1).applyMatrix4(this.rot).add(this.at);
    flip(this.to);
    flip(this.at);
    c.coordinateSystem = camera.coordinateSystem;
    c.position.copy(this.at);
    this.up.set(0, 1, 0).applyMatrix4(this.rot);
    c.up.set(this.up.x, -this.up.y, this.up.z).negate();
    c.lookAt(this.to);
    c.near = camera.near;
    c.far = 420;
    c.updateMatrixWorld();
    c.projectionMatrix.copy(camera.projectionMatrix);
    // everything under the water stays out of the picture (Lengyel, Oblique View Frustum)
    const P = c.projectionMatrix.elements,
      L = this.clip;
    this.plane.setFromNormalAndCoplanarPoint(new Vector3(0, 1, 0), new Vector3(0, h - 0.02, 0)).applyMatrix4(c.matrixWorldInverse);
    L.set(this.plane.normal.x, this.plane.normal.y, this.plane.normal.z, this.plane.constant);
    this.q.set((Math.sign(L.x) + P[8]) / P[0], (Math.sign(L.y) + P[9]) / P[5], -1, (1 + P[10]) / P[14]);
    L.multiplyScalar(1 / L.dot(this.q));
    P[2] = L.x;
    P[6] = L.y;
    P[10] = r.coordinateSystem === WebGPUCoordinateSystem ? L.z : L.z + 1;
    P[14] = L.w;
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    this.stage.draw(c, this.target);
    const t0 = r.getRenderTarget(),
      m = r.getMRT();
    r.setMRT(null);
    r.setRenderTarget(this.sheet);
    this.smear.render(r);
    r.setRenderTarget(t0);
    r.setMRT(m);
    this.on.value = 1;
  }
  dispose() {
    this.target.dispose();
    this.sheet.dispose();
    (this.smear.material as any).dispose();
  }
}

/** Rings where drops land, as a slope. Two sizes of cells so that nobody sees the grid. */
export function rings(power: N): N {
  const cell = (size: number, seed: number): N => {
    const p = positionWorld.xz.div(size).add(seed),
      i = p.floor(),
      f = fract(p),
      h = fract(sin(vec3(dot(i, vec2(127.1, 311.7)), dot(i, vec2(269.5, 183.3)), dot(i, vec2(419.2, 371.9)))).mul(43758.5453)),
      t = fract(time.mul(1.15).add(h.z)),
      d = f.sub(h.xy.mul(0.5).add(0.25)),
      l = length(d).max(1e-3),
      edge = l.sub(t.mul(0.42));
    return d
      .div(l)
      .mul(sin(edge.mul(62)))
      .mul(clamp(float(1).sub(edge.abs().mul(9)), 0, 1))
      .mul(t.oneMinus())
      .mul(h.z.lessThan(power).select(1, 0));
  };
  return cell(0.31, 0).add(cell(0.23, 17.3)).mul(0.11);
}
