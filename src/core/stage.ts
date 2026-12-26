// The renderer and what happens to a frame after it is drawn. Few passes, because each one is a shader somebody has to
// wait for: the scene, the picture rebuilt over time, what glows, and one last pass that does all the rest.
import {
  BlendMode,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  MaterialBlending,
  NearestFilter,
  NoToneMapping,
  PCFShadowMap,
  RenderPipeline,
  RenderTarget,
  SRGBColorSpace,
  Scene,
  Vector2,
  Vector3,
  Vector4,
  WebGPURenderer,
  type Camera,
  type Object3D,
  type PerspectiveCamera,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { crew } from "./crew.ts";
import { along, inside } from "./edges.ts";
import { film } from "./film.ts";
import { addUp, setGrain } from "./grain.ts";
import { motion, taau } from "./taau.ts";
import { Meter } from "./meter.ts";
import { twins } from "./twins.ts";
import { Governor, TIERS, guessTier, type Tier, type TierName } from "./quality.ts";

const {
  Fn,
  If,
  Loop,
  clamp,
  float,
  floor,
  fract,
  hash,
  interleavedGradientNoise,
  ivec2,
  length,
  luminance,
  max,
  min,
  mix,
  mrt,
  output,
  pass,
  perspectiveDepthToViewZ,
  renderOutput,
  rtt,
  screenCoordinate,
  screenUV,
  smoothstep,
  step,
  texture,
  textureLoad,
  textureSize,
  time,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
} = TSL as any;
type N = any;

/** Size of the sheet the drops are drawn on, against the finished picture: half is soft enough to look like something that moves. */
const OVER = 0.5;
/** Pixels on the long side of the picture of what glows. Its smaller copies make the wider halos. */
const GLOW = 512;
/** Looks taken on the way to the sun, and metres after which two thirds of that light has gathered: there is little air in front of what is near. */
const RAYS = 26,
  GATHER = 60;
/** Seconds that the glare of the sun takes to come and to go. */
const GLARE = 0.4;
/** Small halos, as copies of that picture, and how much each one counts. */
const HALOS = [
  [0, 0.42],
  [2, 0.51],
] as const;
/** The wide ones: how wide, for a picture of width 1, and how much they count. The copies are too coarse for these: a lamp would have its glow a hand away from itself. */
const VEILS = [
    [0.011, 0.6],
    [0.04, 0.69],
    [0.082, 0.78],
  ] as const,
  LOOKS = 72,
  OUT = 0.21;

/** A small picture drawn large without showing its squares: four taps that weigh like sixteen (cubic B-spline). */
function smoothly(t: N, at: N, size: N, level: number): N {
  const s = size.div(2 ** level).toVar(),
    p = at.mul(s).sub(0.5).toVar(),
    i = floor(p).toVar(),
    f = fract(p).toVar(),
    o = f.oneMinus().toVar();
  const w0 = o.mul(o).mul(o).div(6).toVar(),
    w1 = f.mul(f).mul(f.mul(3).sub(6)).add(4).div(6).toVar(),
    w3 = f.mul(f).mul(f).div(6).toVar(),
    g0 = w0.add(w1).toVar(),
    g1 = g0.oneMinus().toVar();
  const a = i.sub(0.5).add(w1.div(g0)).div(s).toVar(),
    b = i.add(1.5).add(w3.div(g1)).div(s).toVar(),
    tap = (x: N, y: N) => t.sample(vec2(x, y)).level(float(level)).rgb;
  return tap(a.x, a.y)
    .mul(g0.x)
    .add(tap(b.x, a.y).mul(g1.x))
    .mul(g0.y)
    .add(tap(a.x, b.y).mul(g0.x).add(tap(b.x, b.y).mul(g1.x)).mul(g1.y));
}
/** Back to crisp after frames are averaged over time: AMD's contrast adaptive sharpening, on light squeezed between 0 and 1. */
function crisp(t: N, exposure: N, amount: number): N {
  const p = ivec2(floor(uv().mul(vec2(textureSize(textureLoad(t)))))).toVar(),
    squeeze = (c: N) => {
      const e = max(c, 0).mul(exposure).toVar();
      return e.div(luminance(e).add(1)).sqrt();
    },
    tap = (x: number, y: number) => squeeze(textureLoad(t, p.add(ivec2(x, y))).rgb).toVar();
  // where there is no past yet the picture is one frame old: sharpening it would draw a dark outline around every pixel of it
  const known = smoothstep(0.02, 0.35, textureLoad(t, p).a).mul(0.8).add(0.2);
  const e = tap(0, 0),
    b = tap(0, -1),
    d = tap(-1, 0),
    f = tap(1, 0),
    h = tap(0, 1),
    lo = min(min(b, d), min(f, h)).toVar(),
    hi = max(max(b, d), max(f, h)).toVar();
  const under = min(lo, e).div(max(hi.mul(4), 1e-4)),
    over = max(hi, e)
      .oneMinus()
      .div(min(lo.mul(4).sub(4), -1e-4)),
    k = max(under.negate(), over),
    lobe = clamp(max(k.r, max(k.g, k.b)), -0.1875, 0)
      .mul(known.mul(amount))
      .toVar();
  const s = b.add(d).add(f).add(h).mul(lobe).add(e).div(lobe.mul(4).add(1)).max(0).toVar(),
    q = s.mul(s).toVar();
  return q.div(max(luminance(q).oneMinus(), 0.02)); // squeezed light, let go again: it comes back already exposed
}
/** Looks along the way a thing travels while the shutter is open: a few where it is short, many where it is long and its steps would show. Pixels from one to the other. */
const PATH = 9,
  LONG = 25,
  STEP = 16;
/** The longest a trail gets, as a share of the height of the picture: for what goes by near the wheels, and for what is too far away to go by at all. There only the head
 *  of whoever films turns, and he holds it still: a moon with a trail is a mistake. In metres, where one begins to become the other and where it has. */
const NEAR = 0.065,
  FAR = 0.007,
  HERE = 14,
  THERE = 60;
/** The most light one look can bring along, as the film sees it. A lamp is a thousand times brighter than what is around it: its trail was a bar of dots across the sky. */
const FLASH = 30;
/** Looks are averaged as an eye tells them apart, not as light. Averaged as light, one look in fifteen that finds a bright sky turns the edge of a dark pillar grey, the point next to it
 *  finds two, and along every outline there walked a row of ants. */
const seen = (c: N): N => c.sqrt(),
  lit = (c: N): N => c.mul(c);
/** Metres from the eye. The sky has none. */
const away = (z: N): N => z.lessThan(-0.001).select(z.negate(), 1e4);
/** What moves across the picture leaves a trace on it, as on film: the road under the wheels, the wall that goes by. Who rides along with the camera stays sharp,
 *  and what lies behind him does not drag him along. Gives back the way it goes at this point, how much of the point goes that way, how far the farthest thing in it is,
 *  and how much of the point is something in front of that. */
function going(velocity: N, shutter: N, size: N): [N, N, N, N] {
  // the scene has fewer points than the picture: between one that moves and one that does not there is a slope, not a step, or whoever is sharp has an edge cut with scissors
  const grid = vec2(textureSize(textureLoad(velocity))).toVar(),
    at = uv().mul(grid).sub(0.5).toVar(),
    i = floor(at).toVar(),
    f = fract(at).toVar(),
    way = vec2(0).toVar(),
    far = float(0).toVar(),
    share = float(0).toVar(),
    four: [N, N][] = [];
  for (const [x, y] of [
    [0, 0],
    [1, 0],
    [0, 1],
    [1, 1],
  ]) {
    const v = velocity.load(ivec2(clamp(i.add(vec2(x, y)), vec2(0), grid.sub(1)))).toVar(),
      w = within(v, shutter, size).toVar(),
      part = (x ? f.x : f.x.oneMinus()).mul(y ? f.y : f.y.oneMinus()).toVar();
    four.push([away(v.z).toVar(), part]);
    share.addAssign(smoothstep(1, 3, w.z).mul(part));
    If(w.z.greaterThan(far), () => {
      far.assign(w.z);
      way.assign(w.xy);
    });
  }
  const back = max(max(four[0][0], four[1][0]), max(four[2][0], four[3][0])).toVar();
  return [
    way,
    share,
    back,
    four.reduce((sum: N, [z, part]) => sum.add(smoothstep(0.8, 0.9, z.div(back)).oneMinus().mul(part)), float(0)).toVar(),
  ];
}
const across = (v: N, shutter: N): N => v.xy.mul(vec2(0.5, -0.5)).mul(shutter).mul(v.w.abs());
/** The same, never longer than a trail may get, and in z how many pixels that is. */
function within(v: N, shutter: N, size: N): N {
  const w = across(v, shutter).toVar(),
    px = length(w.mul(size)).toVar(),
    k = min(size.y.mul(mix(NEAR, FAR, smoothstep(HERE, THERE, v.z.negate()))).div(px.max(1e-3)), 1).toVar();
  return vec3(w.mul(k), px.mul(k));
}
/** What goes by in front smears over what is behind it, beyond its own outline: a car by the kerb had an edge cut with scissors. The picture is divided in squares, as tall as half
 *  the longest trail, and each of them says which way its quickest thing goes (x, y), how far from the eye it is (z), and by how many pixels it goes (w). */
const SQUARES = [48, 30] as const,
  SPOTS = 8,
  OVERS = 15;
const quickest = (velocity: N, shutter: N, size: N) =>
  Fn(() => {
    const all = vec2(...SQUARES),
      grid = vec2(textureSize(textureLoad(velocity))).toVar(),
      at = floor(uv().mul(all)).toVar(),
      best = vec4(0).toVar();
    Loop(SPOTS, SPOTS, ({ i, j }: N) => {
      const v = velocity
          .load(
            ivec2(
              min(
                at
                  .add(vec2(float(i), float(j)).add(0.5).div(SPOTS))
                  .div(all)
                  .mul(grid),
                grid.sub(1),
              ),
            ),
          )
          .toVar(),
        w = within(v, shutter, size).toVar();
      If(w.z.greaterThan(best.w).and(v.z.lessThan(-0.001)), () => {
        best.assign(vec4(w.xy, v.z.negate(), w.z));
      });
    });
    return best;
  })();
/** And the one that matters most here, among a square and the eight around it: a trail reaches that far, but only the way it goes. A railing that runs along the road under a pillar
 *  is quicker than the pillar and never crosses the sky above: taken for the quickest thing there, it left the pillar with an edge cut with scissors. */
const around = (squares: N) =>
  Fn(() => {
    const all = vec2(...SQUARES),
      at = floor(uv().mul(all)).toVar(),
      best = vec4(0).toVar(),
      most = float(0).toVar();
    for (let x = -1; x < 2; x++)
      for (let y = -1; y < 2; y++) {
        const q = squares.load(ivec2(clamp(at.add(vec2(x, y)), vec2(0), all.sub(1)))).toVar(),
          far = q.xy.mul(all).mul(0.5).toVar(),
          into = (k: N) => smoothstep(0.03, 0.4, k.abs());
        let score: N = q.w;
        if (x) score = score.mul(into(far.x));
        if (y) score = score.mul(into(far.y));
        if (x && y) score = score.mul(step(0, far.x.mul(far.y).mul(x * y)));
        const s = score.toVar();
        If(s.greaterThan(most), () => {
          most.assign(s);
          best.assign(q);
        });
      }
    return best;
  })();
/** Looks along a trail, added up one step late. The outline of whoever stands in front is softer in the picture than in what is known of its depth: the point next to it passes for
 *  what is behind and wears the colour of what is in front. Dragged along, those points were a comb of bright dashes on every shield and every mudguard. Whoever has something in front
 *  of me right before or right after him on the way is left out. `before`: how much this look is in front of me. */
function beside(sum: N) {
  const held = vec4(0).toVar(),
    mine = float(0).toVar(),
    last = float(0).toVar(),
    spare = (other: N) => mix(other.oneMinus(), 1, mine);
  return {
    next(c: N, before: N) {
      sum.addAssign(held.mul(spare(before)));
      mine.assign(before);
      held.assign(c.mul(spare(last)));
      last.assign(before);
    },
    end() {
      sum.addAssign(held);
    },
  };
}
function trail(sharp: N, t: N, velocity: N, [way, share, back, front]: [N, N, N, N], size: N, shutter: N, exposure: N, squares: N): N {
  // every point starts from a place of its own along the step, nine neighbours from all of them: whoever looks sees one smear, not copies side by side
  const col = seen(sharp).toVar(),
    n = interleavedGradientNoise(screenCoordinate.xy).toVar(),
    look = (at: N) => {
      const c = t.sample(at).level(float(0)).rgb.mul(exposure).max(0).toVar();
      return seen(c.mul(min(float(FLASH).div(max(c.r, max(c.g, c.b)).max(1e-4)), 1)));
    };
  const all = vec2(...SQUARES),
    q = squares
      .load(
        ivec2(
          clamp(
            floor(
              uv()
                .mul(all)
                .add(
                  vec2(n, fract(n.mul(7.31)))
                    .sub(0.5)
                    .mul(0.6),
                ),
            ),
            vec2(0),
            all.sub(1),
          ),
        ),
      )
      .toVar(),
    over = q.w
      .greaterThan(2.5)
      .and(q.z.lessThan(back.mul(0.8)))
      .toVar();
  If(share.greaterThan(0.004), () => {
    // what goes as I go is me; what is behind me shows while I am not there yet, or not any more. Whoever stands in front of me and is still has nothing to do with my trail,
    // and whoever goes by in front is laid over me further down: counted here too, he was twice as dark next to his own outline, and the outline went up in steps
    const sum = vec4(0).toVar(),
      own = length(way).max(1e-6).toVar();
    const gather = (looks: number) => {
      const row = beside(sum);
      Loop(looks, ({ i }: N) => {
        const at = uv()
            .add(way.mul(float(i).add(n).div(looks).sub(0.5)))
            .toVar(),
          v = velocity.sample(at).toVar(),
          z = away(v.z).div(back).toVar(),
          w = max(smoothstep(0.25, 0.7, length(across(v, shutter)).div(own)), smoothstep(1.1, 1.25, z)),
          before = smoothstep(0.8, 0.9, z).oneMinus().toVar();
        row.next(vec4(look(at), 1).mul(w.mul(over.select(before.oneMinus(), 1)).add(1e-3)), before);
      });
      row.end();
    };
    If(own.mul(size.y).lessThan(STEP), () => gather(PATH)).Else(() => gather(LONG));
    col.assign(mix(col, sum.rgb.div(sum.a), share));
  });
  If(over, () => {
    const sum = vec4(0).toVar(),
      rest = vec4(0).toVar(),
      course = q.xy.mul(size).toVar();
    const row = beside(rest);
    // what stands in front goes at a pace of its own, slower than the quickest thing around: its trail is as long as that pace says, and it covers me for as long as I am inside it
    Loop(OVERS, ({ i }: N) => {
      const k = float(i).add(n).div(OVERS).sub(0.5).toVar(),
        at = uv().add(q.xy.mul(k)).toVar(),
        v = velocity.sample(at).toVar(),
        before = smoothstep(0.8, 0.9, away(v.z).div(back)).oneMinus().toVar();
      const its = within(v, shutter, size).toVar(),
        long = its.z.toVar(),
        same = smoothstep(0.55, 0.85, its.xy.mul(size).dot(course).div(long.mul(q.w).max(1e-3))),
        goes = before
          .mul(smoothstep(1, 2.5, long))
          .mul(same)
          .toVar();
      const w = goes
          .mul(smoothstep(0.42, 0.5, k.abs().mul(q.w).div(long.max(1))).oneMinus())
          .mul(min(q.w.div(long.max(1)), 6))
          .toVar(),
        c = look(at).toVar();
      sum.addAssign(vec4(c, 1).mul(w));
      row.next(vec4(c, 1).mul(goes.oneMinus()), before);
    });
    row.end();
    // a point on the outline itself is neither the one nor the other: what is behind it has to be asked of its neighbours, or the outline is a line drawn in ink.
    // The picture is finer than what is known of its depth: the outline is also whoever has one of those points next to him, on the way of the trail
    const grid = vec2(textureSize(textureLoad(velocity))),
      next = q.xy
        .div(length(q.xy.mul(grid)).max(1e-4))
        .mul(1.4)
        .toVar(),
      near = (k: number) => smoothstep(0.8, 0.9, away(velocity.sample(uv().add(next.mul(k))).z).div(back)).oneMinus(),
      rim = max(smoothstep(0, 0.2, front), max(near(1), near(-1)));
    col.assign(
      mix(mix(col, rest.rgb.div(rest.a.max(1e-3)), rim.mul(min(rest.a, 1))), sum.rgb.div(sum.a.max(1e-3)), min(sum.a.div(OVERS), 1)),
    );
  });
  return lit(col);
}

export class Stage {
  readonly scene = new Scene();
  /** Things too quick to have a past, such as drops. Where a frame is put together over time they are drawn apart, clean, and laid over it. */
  readonly over = new Scene();
  private overPass: N = null;
  /** In those drawings: how far behind the eye the scene is, as view z. Null where they are drawn with everything else. */
  wall: N = null;
  renderer!: WebGPURenderer;
  tier!: Tier;
  camera!: PerspectiveCamera;
  readonly governor = new Governor();
  readonly meter = new Meter();
  /** Set by the places: how bright, how much veil, how dark the black between two scenes. */
  readonly look = {
    exposure: uniform(1),
    fade: uniform(0),
    bloom: uniform(0.12),
    grain: uniform(0.028),
    /** Share of a frame the shutter stays open. */ shutter: uniform(0.5),
    vignette: uniform(0.2),
    /** The grey glass a photographer slides in front of the lens to hold back a bright sky. It also keeps the words at the top readable. */ graded:
      uniform(1),
    contrast: uniform(1),
    colour: uniform(1),
    paper: uniform(1),
    /** The most contrast that shadows get. */ toe: uniform(1.25),
    /** The colour that shadows keep. */ deep: uniform(0.68),
    /** What the photographer calls white: under a low sun nobody shoots with the film of midday. */ white: uniform(
      new Vector3(1, 1, 1),
    ) as N,
    fadeColor: uniform(vec3(0)) as N,
    /** Where the sun is on the picture, and how much it pours between the things in front of it. */ rays: uniform(new Vector4()),
    /** The colour of the light that pours. */ pour: uniform(new Vector3(1.7, 0.92, 0.5)),
  };
  /** Towards the sun, and how thick the air it shines through is. */
  readonly sunward = new Vector3();
  shafts = 0;
  /** How bright something has to be to count as sun. */ blaze = 3;
  private spot = new Vector3();
  private pipeline!: RenderPipeline;
  private scenePass: N;
  private glow: N = null;
  private veil: N = null;
  private streaks: N = null;
  private beams: N = null;
  private sheetSize = uniform(new Vector2(GLOW, GLOW)) as N;
  private factor = 1;
  private size = new Vector2();
  /** What the glare was a moment ago, for the wide veil and for the beams. A trunk that passes in front of a low sun takes the glare away in half a second: from one frame to the next it is a lamp somebody switches. */
  private was: [N, RenderTarget][] = [];
  private anew = uniform(1) as N;
  private anewWide = uniform(1) as N;
  /** `cut`: what was there a moment ago belongs to another picture. */
  linger(dt: number, cut: boolean) {
    const k = cut || !this.was.length ? 1 : 1 - Math.exp(-dt / GLARE);
    this.anew.value = k;
    this.anewWide.value = this.shafts > 0 ? k : 1; /* by night the veil is that of the lamps, and it goes with them */
  }
  /** Called when the machine asks for less, 1 to 3: whoever can do with less does, and no shader changes. */
  onThrift: ((level: number) => void) | null = null;
  constructor(readonly canvas: HTMLCanvasElement) {}
  get webgpu() {
    return !!(this.renderer.backend as any).isWebGPUBackend;
  }

  async init(camera: PerspectiveCamera) {
    this.camera = camera;
    const forceWebGL = new URLSearchParams(location.search).has("webgl");
    this.renderer = new WebGPURenderer({
      canvas: this.canvas,
      antialias: false,
      forceWebGL,
      powerPreference: "high-performance",
      trackTimestamp: false,
    });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.renderer.toneMapping = NoToneMapping;
    this.renderer.info.autoReset = false;
    await this.renderer.init();
    twins(this.renderer.backend);
    crew.join((this.renderer.backend as N).device);
    this.tier = TIERS[guessTier(this.webgpu) as TierName];
    this.governor.room = this.tier.room;
    this.governor.budget = this.tier.budget;
    this.build();
    this.resize();
  }

  private build() {
    const { scene, camera, look: L } = this,
      t = this.tier,
      p = (this.scenePass = pass(scene, camera, { samples: t.temporal ? 0 : 4 }));
    addUp(t.temporal);
    if (!t.temporal) inside();
    if (t.temporal) p.setMRT(mrt({ output, velocity: motion }).setBlendMode("velocity", new BlendMode(MaterialBlending)));
    if (t.temporal) {
      this.overPass = pass(this.over, camera, { samples: 0, depthBuffer: false });
      this.overPass.setResolutionScale(OVER);
      const o = this.overPass,
        draw = o.updateBefore;
      o.updateBefore = (f: N) => {
        const on = this.over.children.some((c) => c.visible);
        if (on || this.fell) draw.call(o, f);
        this.fell = on;
      };
      this.wall = perspectiveDepthToViewZ(texture(p.renderTarget.depthTexture).sample(screenUV).r, p._cameraNear, p._cameraFar);
    }
    const raw = p.getTextureNode("output"),
      beauty = t.temporal ? (taau(raw, p.getTextureNode("depth"), p.getTextureNode("velocity"), camera) as N).getTextureNode() : raw;
    this.meter.watch(
      raw,
      t.temporal ? (at: N) => perspectiveDepthToViewZ(p.getTextureNode("depth").sample(at).r, p._cameraNear, p._cameraFar).negate() : null,
    );
    if (t.bloom) {
      const bright = Fn(() => {
        const step = float(0.25).div(this.sheetSize).toVar();
        let sum: N = vec3(0);
        for (let i = 0; i < 4; i++)
          for (let j = 0; j < 4; j++) {
            const c = clamp(beauty.sample(uv().add(vec2(i - 1.5, j - 1.5).mul(step))).rgb, 0, 60).toVar();
            sum = sum.add(c.mul(smoothstep(1, 1.12, luminance(c))));
          }
        return vec4(sum.div(16), 1);
      });
      this.glow = rtt(bright(), GLOW, GLOW, {
        type: HalfFloatType,
        depthBuffer: false,
        generateMipmaps: true,
        minFilter: LinearMipmapLinearFilter,
        magFilter: LinearFilter,
      });
    }
    const past =
        t.bloom && this.webgpu
          ? [GLOW / 2, GLOW].map(
              (n) => new RenderTarget(n, n, { type: HalfFloatType, depthBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter }),
            )
          : [],
      kept = (i: number, now: N, k: N): N =>
        past[i] ? mix((texture(past[i].texture) as N).sample(uv()).level(float(0)).rgb, now, k) : now;
    if (t.bloom) {
      // a spiral of looks around every point, wider and wider: near ones at the sharp copies, far ones at the soft ones
      const round = Fn(() => {
        const wide = float(this.sheetSize.x),
          flat = vec2(1, wide.div(this.sheetSize.y)),
          taps: [number, number, number][] = [];
        let all = 0,
          sum: N = vec3(0);
        for (let i = 0; i < LOOKS; i++) {
          const r = OUT * ((i + 0.5) / LOOKS) ** 1.45,
            dr = OUT * (((i + 1) / LOOKS) ** 1.45 - (i / LOOKS) ** 1.45),
            k = VEILS.reduce((a, [s, c]) => a + (c / (2 * Math.PI * s * s)) * Math.exp((-r * r) / (2 * s * s)), 0) * 2 * Math.PI * r * dr;
          all += k;
          taps.push([
            r,
            k,
            Math.max(
              0,
              Math.log2(Math.sqrt(2 * Math.PI * r * dr) * GLOW) +
                /* each look as wide as its neighbours: narrower, and a street lamp by night has a cloud of smoke on one side */ 1.1,
            ),
          ]);
        }
        const total = VEILS.reduce((a, [, c]) => a + c, 0);
        taps.forEach(([r, k, level], i) => {
          const a = i * 2.39996;
          sum = sum.add(
            this.glow
              .sample(uv().add(vec2(Math.cos(a) * r, Math.sin(a) * r).mul(flat)))
              .level(float(level))
              .rgb.mul((k * total) / all),
          );
        });
        return vec4(kept(0, sum, this.anewWide), 1);
      });
      this.veil = rtt(round(), GLOW / 2, GLOW / 2, {
        type: HalfFloatType,
        depthBuffer: false,
        minFilter: LinearFilter,
        magFilter: LinearFilter,
      });
    }
    // light that comes through the arches and the pines: what glows, smeared away from the sun. Drawn small, because it is soft, and smoothed when it is used
    if (t.bloom) {
      const smear = Fn(() => {
        const R = L.rays as N,
          sum = vec3(0).toVar();
        If(R.z.greaterThan(0.001), () => {
          const to = R.xy.sub(uv()).mul(0.94).toVar(),
            n = interleavedGradientNoise(screenCoordinate.xy).toVar();
          Loop(RAYS, ({ i }: N) => {
            const k = float(i).add(n).div(RAYS).toVar(),
              c = this.glow
                .sample(uv().add(to.mul(k)))
                .level(float(1))
                .rgb.toVar(),
              l = luminance(c).toVar();
            sum.addAssign(
              mix(vec3(L.pour).mul(l), c, 0.25)
                .mul(smoothstep(R.w, R.w.mul(2.4), l))
                .mul(k.mul(0.8).add(0.2)),
            );
          });
          sum.mulAssign(R.z.div(RAYS));
        });
        return vec4(sum, 1);
      });
      this.streaks = rtt(smear(), GLOW, GLOW, {
        type: HalfFloatType,
        depthBuffer: false,
        minFilter: LinearFilter,
        magFilter: LinearFilter,
      });
      // every point started its looks from a different place, and any nine neighbours together from all of them: averaged, the grain is gone. Left there it was a printer's screen over the pines
      const even = Fn(() => {
        const px = float(1).div(this.sheetSize).toVar();
        let sum: N = vec3(0);
        for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) sum = sum.add(this.streaks.sample(uv().add(vec2(i, j).mul(px))).rgb);
        return vec4(kept(1, sum.div(9), this.anew), 1);
      });
      this.beams = rtt(even(), GLOW, GLOW, { type: HalfFloatType, depthBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter });
    }
    this.was = past.map((r, i) => [i ? this.beams : this.veil, r]);
    past.forEach((r) => this.renderer.initRenderTarget(r));
    const graded = Fn(() => {
      const uvc = screenUV.sub(0.5),
        r2 = uvc.dot(uvc),
        sheet = this.sheetSize;
      const speed = t.temporal ? p.getTextureNode("velocity") : null,
        canvas = t.temporal ? vec2(textureSize(textureLoad(beauty))).toVar() : null,
        moved = t.temporal ? going(speed, L.shutter, canvas) : null,
        way = moved?.[0],
        small = { type: HalfFloatType, depthBuffer: false, minFilter: NearestFilter, magFilter: NearestFilter };
      const squares = t.temporal
        ? rtt(around(rtt(quickest(speed, L.shutter, vec2(textureSize(textureLoad(beauty)))), ...SQUARES, small)), ...SQUARES, small)
        : null;
      let col: N = t.temporal
        ? trail(crisp(beauty, L.exposure, 0.78), beauty, speed, moved!, canvas, L.shutter, L.exposure, squares)
        : along(beauty, L.exposure).toVar();
      if (this.overPass) {
        const drops = this.overPass.getTextureNode("output").sample(uv()).toVar();
        col = col.mul(drops.a.oneMinus()).add(drops.rgb.mul(L.exposure));
      }
      if (t.bloom) {
        let halo: N = vec3(0);
        for (const [level, k] of HALOS) halo = halo.add(smoothly(this.glow, uv(), sheet, level).mul(k));
        halo = halo.add(smoothly(this.veil, uv(), sheet.div(2), 0));
        col = col.add(halo.mul(L.bloom).mul(L.exposure));
      }
      if (t.bloom) {
        const beams = smoothly(this.beams, uv(), sheet, 0).mul(L.exposure).toVar();
        if (!t.temporal) beams.mulAssign(0.55);
        // four looks at how far things are, between one pixel of the scene and the next and along the way they go: edges stay clean and do not shiver
        else {
          const depth = p.getTextureNode("depth"),
            d = float(0.6)
              .div(vec2(textureSize(textureLoad(depth))))
              .toVar(),
            air = (x: number, y: number, k: number) =>
              perspectiveDepthToViewZ(depth.sample(uv().add(vec2(x, y).mul(d)).add(way.mul(k))).r, p._cameraNear, p._cameraFar)
                .div(GATHER)
                .exp()
                .oneMinus();
          beams.mulAssign(
            air(-0.4, -1, -0.375)
              .add(air(1, -0.4, -0.125))
              .add(air(0.4, 1, 0.125))
              .add(air(-1, 0.4, 0.375))
              .mul(0.25),
          );
        }
        col = col.add(beams);
      }
      col = col
        .mul(mix(1, smoothstep(0.95, 0.12, r2), L.vignette))
        .mul(mix(1, smoothstep(-0.12, 0.4, screenUV.y).mul(0.72).add(0.28), L.graded));
      col = mix(col, vec3(L.fadeColor), L.fade);
      col = renderOutput(vec4(film(col.mul(L.white), L.contrast, L.colour, L.paper, L.toe, L.deep), 1), NoToneMapping, SRGBColorSpace).rgb;
      // and a last touch that every place shares
      const l = luminance(col).toVar();
      col = mix(vec3(l), col, 1.16);
      col = col
        .mul(col.mul(-0.24).add(1.16))
        .sub(0.006)
        .add(smoothstep(0.86, 1, col).mul(0.087)); // paper stays paper, only what burns is white
      const g = hash(screenCoordinate.x.add(screenCoordinate.y.mul(1920)).add(time.fract().mul(4096))).sub(0.5);
      return vec4(col.add(g.mul(L.grain).mul(float(1).sub(l.mul(0.7)))).max(0), 1);
    });
    this.pipeline = new RenderPipeline(this.renderer, graded());
    this.pipeline.outputColorTransform = false;
  }
  /** A smaller picture of the scene, drawn with the very same shaders as the big one: same attachments, nothing new to compile. */
  sheet(w: number, h: number, o: object = {}) {
    const t = this.tier.temporal,
      r = new RenderTarget(w, h, { type: HalfFloatType, count: t ? 2 : 1, samples: t ? 0 : 4, ...o });
    r.textures[0].name = "output";
    if (t) {
      const v = r.textures[1];
      v.name = "velocity";
      v.generateMipmaps = false;
      v.minFilter = v.magFilter = NearestFilter;
    }
    return r;
  }
  /** Draws the scene on a sheet, or on one face of a cube. */
  draw(camera: Camera, target: RenderTarget, face = 0) {
    const r = this.renderer,
      m = r.getMRT(),
      t = r.getRenderTarget();
    r.setMRT(target.textures.length > 1 ? this.scenePass._mrt : null);
    r.setRenderTarget(target, face);
    r.render(this.scene, camera);
    r.setRenderTarget(t);
    r.setMRT(m);
  }
  /** Compiles what is about to appear, exactly as it will be drawn, without holding anybody up. Culling and layers are set aside: what is behind
   *  the corner and what only shows up in reflections and shadows is ready too. `hurry`: nobody is riding yet, so do not wait for a frame between
   *  one bit of work and the next (three does, and at start-up that doubles the wait). */
  async compile(o: Object3D, progress?: (k: number) => void, hurry = false) {
    await (hurry ? hurried(() => this.gather(o, progress)) : this.gather(o, progress));
  }
  /** The same for something that comes and goes without warning. It shows itself only to be read: the shaders are asked for before anybody else can look. */
  async prepare(o: Object3D) {
    const was = o.visible;
    let job: Promise<void>;
    o.visible = true;
    try {
      job = this.overPass && o.parent === this.over ? this.overPass.compileAsync(this.renderer) : this.compile(o);
    } finally {
      o.visible = was;
    }
    await job;
  }
  /** A dress rehearsal. `frame` draws everything once, shadows, reflections and last touches included, but every shader still missing is asked
   *  for in the background and whatever needs it is skipped. The page keeps breathing while they arrive; what was drawn meanwhile is not good. */
  async rehearse(frame: () => void) {
    const b = this.renderer.backend as any,
      jobs: Promise<void>[] = [],
      make = b.createRenderPipeline,
      draw = b.draw;
    b.createRenderPipeline = function (o: N, p: N) {
      return make.call(this, o, p ?? jobs);
    };
    b.draw = function (o: N, info: N) {
      if (this.get(o.pipeline).pipeline) draw.call(this, o, info);
    };
    await hurried(async () => {
      try {
        frame();
      } finally {
        delete b.createRenderPipeline;
        delete b.draw;
      }
      await Promise.all(jobs);
    });
  }
  /** Milliseconds the graphics card needs for a frame, asked before anybody is looking. */
  async measure(frame: () => void, n = 4) {
    const q = (this.renderer.backend as any).device?.queue;
    if (!q) return 0;
    frame();
    await q.onSubmittedWorkDone();
    const t = performance.now();
    for (let i = 0; i < n; i++) frame();
    await q.onSubmittedWorkDone();
    return (performance.now() - t) / n;
  }
  /** Shaders of something that has just arrived, asked for while the rest is still on the way: the graphics card works, the visitor waits less. */
  ahead(o: Object3D) {
    this.asked.push(this.compile(o, undefined, true).catch(() => {}));
  }
  /** The same for the passes that need nothing but themselves. */
  aheadOfAll() {
    this.asked.push(this.rehearse(() => this.render()).catch(() => {}));
  }
  async caughtUp() {
    while (this.asked.length) await Promise.all(this.asked.splice(0));
  }
  private asked: Promise<void>[] = [];
  private async gather(o: Object3D, progress?: (k: number) => void) {
    const r = this.renderer,
      p = this.scenePass,
      t = r.getRenderTarget(),
      m = r.getMRT(),
      hidden: Object3D[] = [],
      c = this.camera.clone() as PerspectiveCamera;
    c.layers.enableAll();
    c.updateMatrixWorld();
    p._setupRenderTarget(r);
    r.getDrawingBufferSize(this.size);
    p.setSize(this.size.x, this.size.y);
    r.setRenderTarget(p.renderTarget);
    r.setMRT(p._mrt);
    o.traverse((c) => {
      if (c.frustumCulled) {
        c.frustumCulled = false;
        hidden.push(c);
      }
    });
    let job: Promise<void>;
    try {
      job = r.compileAsync(o, c, this.scene, ((e: ProgressEvent) => progress?.(e.loaded / Math.max(1, e.total))) as any) as Promise<void>;
    } finally {
      hidden.forEach((c) => (c.frustumCulled = true));
      r.setRenderTarget(t);
      r.setMRT(m);
    }
    await job;
  }
  resize() {
    const w = innerWidth,
      h = innerHeight,
      t = this.tier,
      dpr = Math.min(devicePixelRatio || 1, t.maxDpr, Math.max(1, Math.sqrt((t.pixels * 1e6) / (w * h))));
    // the canvas keeps the sharp size when frames are rebuilt over time, otherwise it is what is drawn
    const out = t.temporal ? dpr : Math.min(dpr, t.scale * this.factor * Math.max(1, dpr * 0.8));
    this.renderer.setPixelRatio(out);
    this.renderer.setSize(w, h, false);
    this.scenePass.setResolutionScale(t.temporal ? Math.min(1, (t.scale * this.factor) / dpr) : 1);
    if (this.glow) {
      const side = (a: number, b: number) => Math.max(64, Math.round((GLOW * Math.min(1, a / b)) / 64) * 64);
      const a = side(w, h),
        b = side(h, w);
      for (const [g, k] of [
        [this.glow, 1],
        [this.veil, 2],
        [this.streaks, 1],
        [this.beams, 1],
      ]) {
        g.width = a / k;
        g.height = b / k;
        g.setSize(a / k, b / k);
      }
      this.was.forEach(([, r], i) => {
        r.setSize(i ? a : a / 2, i ? b : b / 2);
        this.renderer.initRenderTarget(r);
      });
      this.anew.value = this.anewWide.value = 1;
      this.sheetSize.value.set(a, b);
    }
  }
  /** Feed with the time a frame took: sharpness follows, then the extras. The shaders never change under somebody's wheels. */
  govern(ms: number, dt: number) {
    this.ask();
    const s = this.governor.sample(ms, dt);
    if (Math.abs(this.governor.factor - this.factor) > 0.01) this.sharpness(this.governor.factor);
    if (s) this.onThrift?.(s);
  }
  /** Now and then, how long a frame really keeps the machine busy. */
  private ask() {
    const q = (this.renderer.backend as any).device?.queue,
      g = this.governor;
    if (!q || g.room <= 1 || this.asking || ++this.turn % 24) return;
    this.asking = true;
    const t = performance.now();
    queueMicrotask(
      () =>
        void q.onSubmittedWorkDone().then(
          () => {
            const c = performance.now() - t;
            g.cost = g.cost ? g.cost + (c - g.cost) * 0.25 : c;
            this.asking = false;
          },
          () => {},
        ),
    );
  }
  private asking = false;
  private turn = 0;
  /** Moves the clock of the shaders by hand. */
  beat(dt: number) {
    const f = (this.renderer as any)._nodes.nodeFrame;
    f.frameId++;
    f.deltaTime = dt;
    f.time = this.shown = (this.shown ?? f.time) + dt;
  }
  private shown: number | null = null;
  sharpness(k: number) {
    this.factor = this.governor.factor = k;
    this.resize();
  }
  /** The sun on the picture. Out of the frame its light still comes in from the side, then no more. */
  private pour() {
    const r = this.look.rays.value as Vector4,
      c = this.camera,
      p = this.spot;
    r.z = 0;
    if (this.shafts <= 0) return;
    c.updateMatrixWorld();
    const front = p.set(0, 0, -1).transformDirection(c.matrixWorld).dot(this.sunward);
    if (front < 0.2) return;
    p.copy(this.sunward).multiplyScalar(1000).add(c.position).project(c);
    const out = Math.max(Math.abs(p.x), Math.abs(p.y));
    r.set(p.x * 0.5 + 0.5, 0.5 - p.y * 0.5, this.shafts * Math.min(1, Math.max(0, (1.7 - out) / 0.7)), this.blaze);
  }
  /** Something was on that sheet the last time: when it is gone the sheet is wiped once, then left alone. */
  private fell = true;
  /** Whoever has to know where the camera is before the picture is drawn. */
  readonly before = new Set<(c: PerspectiveCamera) => void>();
  render() {
    this.before.forEach((f) => f(this.camera));
    const [, lines, k] = this.resolution;
    setGrain(this.camera.fov, lines * k);
    this.pour();
    this.renderer.info.reset();
    this.pipeline.render();
    for (const [now, was] of this.was) this.renderer.copyTextureToTexture(now.renderTarget.texture, was.texture);
    this.meter.read(this.renderer, this.camera);
  }
  get resolution() {
    this.renderer.getDrawingBufferSize(this.size);
    return [this.size.x, this.size.y, this.scenePass.getResolutionScale?.() ?? 1];
  }
}
/** Work that three spreads over many frames, done without waiting for them. */
const calm = globalThis.requestAnimationFrame;
let hurrying = 0;
async function hurried<T>(job: () => Promise<T>): Promise<T> {
  if (!hurrying++)
    globalThis.requestAnimationFrame = (f) => {
      if (f.length) return calm.call(globalThis, f);
      /* three's own clock keeps its pace: running free it would eat every other task */ const c = new MessageChannel();
      c.port1.onmessage = () => f(performance.now());
      c.port2.postMessage(0);
      return 0;
    };
  try {
    return await job();
  } finally {
    if (!--hurrying) globalThis.requestAnimationFrame = calm;
  }
}
