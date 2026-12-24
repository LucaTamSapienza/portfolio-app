// The renderer and what happens to a frame after it is drawn.
import { AgXToneMapping, NoToneMapping, PCFShadowMap, RenderPipeline, SRGBColorSpace, Scene, Vector2, WebGPURenderer, type Object3D, type PerspectiveCamera } from "three/webgpu";
import { Fn, mix, mrt, output, pass, renderOutput, screenUV, uniform, vec3, vec4, velocity, float, luminance, hash, time, screenCoordinate, smoothstep } from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { taau } from "three/addons/tsl/display/TAAUNode.js";
import { sharpen } from "three/addons/tsl/display/SharpenNode.js";
import { Meter } from "./meter.ts";
import { Governor, TIERS, guessTier, type Tier, type TierName } from "./quality.ts";

export class Stage {
  readonly scene = new Scene();
  renderer!: WebGPURenderer; tier!: Tier; camera!: PerspectiveCamera;
  readonly governor = new Governor(); readonly meter = new Meter();
  /** Set by the places: how bright, how much veil, how dark the black between two scenes. */
  readonly look = { exposure: uniform(1), fade: uniform(0), bloom: uniform(0.12), grain: uniform(0.028), vignette: uniform(0.32), warmth: uniform(0), fadeColor: uniform(vec3(0)) as any };
  private pipeline!: RenderPipeline; private scenePass: any; private factor = 1; private size = new Vector2();
  onTier: ((t: Tier) => void) | null = null;
  constructor(readonly canvas: HTMLCanvasElement) {}
  get webgpu() { return !!(this.renderer.backend as any).isWebGPUBackend; }

  async init(camera: PerspectiveCamera) {
    this.camera = camera;
    const forceWebGL = new URLSearchParams(location.search).has("webgl");
    this.renderer = new WebGPURenderer({ canvas: this.canvas, antialias: false, forceWebGL, powerPreference: "high-performance", trackTimestamp: false });
    this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = PCFShadowMap; this.renderer.toneMapping = NoToneMapping; this.renderer.info.autoReset = false;
    await this.renderer.init();
    this.setTier(guessTier(this.webgpu));
  }
  setTier(name: TierName) { this.tier = TIERS[name]; this.build(); this.resize(); this.onTier?.(this.tier); }

  private build() {
    const { scene, camera, look } = this, t = this.tier, L: any = look;
    this.pipeline?.dispose();
    const p = pass(scene, camera, { samples: t.temporal ? 0 : 4 }); this.scenePass = p;
    let c: any;
    if (t.temporal) {
      p.setMRT(mrt({ output, velocity }));
      c = taau(p.getTextureNode("output"), p.getTextureNode("depth"), p.getTextureNode("velocity"), camera);
    } else c = p.getTextureNode("output");
    const beauty = c; this.meter.source = p.getTextureNode("output");
    if (t.bloom) c = c.add(bloom(beauty, 1, 0.72, 1.05).mul(L.bloom));
    const graded = Fn(() => {
      const uvc = screenUV.sub(0.5), r2 = uvc.dot(uvc);
      let col: any = c.rgb.mul(L.exposure).mul(mix(1, smoothstep(0.95, 0.12, r2), L.vignette));
      col = mix(col, vec3(L.fadeColor), L.fade);
      col = renderOutput(vec4(col, 1), AgXToneMapping, SRGBColorSpace).rgb;
      // AgX is flat by design: a little contrast and colour back, as a colourist would
      const l = luminance(col); col = mix(vec3(l), col, 1.16); col = col.mul(col.mul(-0.24).add(1.16)).sub(0.006);
      const g = hash(screenCoordinate.x.add(screenCoordinate.y.mul(1920)).add(time.fract().mul(4096))).sub(0.5);
      return vec4(col.add(g.mul(L.grain).mul(float(1).sub(l.mul(0.7)))).max(0), 1);
    })();
    this.pipeline = new RenderPipeline(this.renderer, t.temporal ? sharpen(graded as any, 0.35 as any) : graded); this.pipeline.outputColorTransform = false;
  }
  /** Compiles what is about to appear, exactly as the scene pass will draw it, while the ride goes on. */
  async compile(o: Object3D) {
    const r = this.renderer, p = this.scenePass, t = r.getRenderTarget(), m = r.getMRT(), hidden: Object3D[] = []; if (!p._setupRenderTarget) return;
    p._setupRenderTarget(r); r.getDrawingBufferSize(this.size); p.setSize(this.size.x, this.size.y); r.setRenderTarget(p.renderTarget); r.setMRT(p._mrt);
    o.traverse((c) => { if (c.frustumCulled) { c.frustumCulled = false; hidden.push(c); } }); let job: Promise<void>;
    try { job = r.compileAsync(o, this.camera, this.scene) as Promise<void>; } finally { hidden.forEach((c) => (c.frustumCulled = true)); r.setRenderTarget(t); r.setMRT(m); }
    await job;
  }
  resize() {
    const w = innerWidth, h = innerHeight, dpr = Math.min(devicePixelRatio || 1, this.tier.maxDpr), t = this.tier;
    // the canvas keeps the sharp size when frames are rebuilt over time, otherwise it is what is drawn
    const out = t.temporal ? dpr : Math.min(dpr, t.scale * this.factor * Math.max(1, dpr * 0.8));
    this.renderer.setPixelRatio(out); this.renderer.setSize(w, h, false);
    this.scenePass.setResolutionScale(t.temporal ? Math.min(1, (t.scale * this.factor) / dpr) : 1);
  }
  /** Feed with the time a frame took: quality follows. */
  govern(ms: number, dt: number) {
    const s = this.governor.sample(ms, dt), order: TierName[] = ["low", "medium", "high", "ultra"];
    if (Math.abs(this.governor.factor - this.factor) > 0.01) { this.factor = this.governor.factor; this.resize(); }
    if (s === "down") { const i = order.indexOf(this.tier.name); if (i > 0) this.setTier(order[i - 1]); }
  }
  render() { this.renderer.info.reset(); this.pipeline.render(); this.meter.read(this.renderer); }
  get resolution() { this.renderer.getDrawingBufferSize(this.size); return [this.size.x, this.size.y, this.scenePass.getResolutionScale?.() ?? 1]; }
}
