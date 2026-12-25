// One sun, three shadow maps: the whole place drawn once, a sharper piece around the rider redrawn every few metres,
// and a small one every frame for whatever moves. Buildings cost nothing per frame and the scooter still gets a crisp shadow.
import { DirectionalLight, Object3D, ShadowBaseNode, Vector3 } from "three/webgpu";
import { Fn, float, mix, positionWorld, property, shadow, smoothstep, uniform, vec4 } from "three/tsl";
import { Sheet, penumbra } from "./penumbra.ts";

/** Things that never move cast into the first two maps, things that move into the third; puddles show everything that is not wet itself.
 *  `userData.unseen` keeps something out of all of them, `userData.shadeOnly` out of every picture: only its shadow is there. */
export const STATIC = 1, MOVING = 2, MIRRORED = 3;
/** Of what never moves, the part that a phone puts in its reflections: houses, roads and hills, without their window sills. */
export const BIG = 4;
/** The same without what is wet: a mirror that looks into itself shows nothing. */
export const DRY = 5;
/** Crowns of trees, for the paint of the scooter: it wants houses and pines, not door bells. */
export const CROWNS = 7;
/** Too small to be missed in a puddle: door bells, wires, and whatever stands so far away that it is drawn with a handful of triangles. A lamp is never one of them. */
const speck = (o: any) => /^pieces:tiny/.test(o.name) || (o.parent?.name === "furniture" && /_lod1$/.test(o.name) && !/lamp|light/.test(o.name));
const trinket = (o: any) => { if (!o.isMesh) return true; if (/^(pieces:|parked_|trees)/.test(o.name) || o.parent?.name === "furniture") return true; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); return o.geometry.boundingSphere.radius < 2.5; };
const wet = (o: any) => [o.material].flat().some((m: any) => m?.userData?.wet);
const join = (o: Object3D, layer: number) => o.traverse((c) => { if (c.userData.unseen) return; if (c.userData.shadeOnly) { c.layers.set(layer); return; } c.layers.enable(layer); if (/^trees/.test(c.name)) c.layers.enable(CROWNS); if (!wet(c) && !speck(c)) c.layers.enable(MIRRORED); if (layer === STATIC && !trinket(c)) { c.layers.enable(BIG); if (!wet(c)) c.layers.enable(DRY); } });
export const asStatic = (o: Object3D) => join(o, STATIC);
export const asMoving = (o: Object3D) => join(o, MOVING);
/** So far away that nobody can tell it is there: it leaves every picture and keeps the shadow that was drawn for it. */
export const away = (o: Object3D, far: boolean) => o.traverse((c) => { const d = c.userData; if (far) { d.near ??= c.layers.mask; c.layers.mask &= 1 << STATIC; } else if (d.near !== undefined) { c.layers.mask = d.near; delete d.near; } });

/** 0 to 1: how much of the sun this point sees. Written while the light of the sun is worked out, for whoever comes after. */
export const sunlit = property("float", "SunLit");

class Caster extends Object3D { sheet = new Sheet(); target = new Object3D(); castShadow = true; shadow: any = null; span = 10; reach = 60; color: any = null; type = "SunCaster"; }

export class SunShadow extends ShadowBaseNode {
  readonly casters: Caster[] = [];
  private maps: any[] = [];
  private focus = uniform(new Vector3()); private nearR = uniform(30); private strength = uniform(1);
  private dir = new Vector3(0, -1, 0); private at = new Vector3(1e9, 0, 0); private r = new Vector3(); private u = new Vector3(); private c = new Vector3();
  constructor(readonly sun: DirectionalLight, o: { far: number; near: number; moving: number; nearSpan: number; movingSpan: number; /** Edges as soft as the distance asks: it takes an eye that adds up its frames. */ soft?: boolean }) {
    super(sun);
    for (const [size, span, layer] of [[o.far, 400, STATIC], [o.near, o.nearSpan, STATIC], [o.moving, o.movingSpan, MOVING]] as const) {
      const c = new Caster(), s = sun.shadow.clone() as any; c.shadow = s; c.span = span; s.shadowNode = undefined;
      s.mapSize.set(size, size); s.camera.layers.set(layer); s.autoUpdate = false; s.needsUpdate = true; c.name = `sun-${span}`;
      // the first sun comes over a roof a hundred and fifty metres away: that edge, on the road, is ten steps long and not a line
      if (o.soft) s.filterNode = penumbra(c.sheet, layer === MOVING ? { looks: 5, taps: 12, widest: 0.09, still: true } : span === 400 ? { looks: 6, taps: 8, widest: 0.85 } : { looks: 6, taps: 10, widest: 0.85 });
      if (span === 400) c.sheet.least.value = 1.6; this.casters.push(c); this.maps.push(shadow(c as any, s));
    }
    this.nearR.value = o.nearSpan / 2;
  }
  attach(parent: Object3D) { for (const c of this.casters) parent.add(c, c.target); }
  set intensity(v: number) { this.strength.value = v; }
  /** How wide the sun is in this air, for its shadows. */
  set disc(v: number) { for (const c of this.casters) c.sheet.disc.value = v; }
  /** Call when the place or the hour changes. */
  aim(toward: Vector3, centre: Vector3, span: number, reach: number) {
    this.dir.copy(toward).normalize().negate();
    const f = this.casters[0]; f.span = span; f.reach = reach; this.put(f, centre); this.casters[1].reach = Math.min(reach, 220); this.casters[2].reach = 26; this.at.set(1e9, 0, 0); f.shadow.needsUpdate = true;
  }
  refresh() { this.at.set(1e9, 0, 0); this.casters[0].shadow.needsUpdate = true; }
  /** Metres covered by the map of what moves: tight while riding, wider when somebody walks around. */
  set moving(m: number) { this.casters[2].span = m; }
  /** Every frame, with the point the eye cares about. */
  follow(p: Vector3) {
    const n = this.casters[1];
    if (this.at.distanceTo(p) > n.span * 0.16) { this.at.copy(p); this.put(n, p); n.shadow.needsUpdate = true; this.focus.value.copy(p); }
    this.put(this.casters[2], p); this.casters[2].shadow.needsUpdate = true;
  }
  private put(c: Caster, p: Vector3) {
    const cam = c.shadow.camera, h = c.span / 2, texel = c.span / c.shadow.mapSize.width;
    if (cam.right !== h || cam.far !== c.reach * 2) { cam.left = cam.bottom = -h; cam.right = cam.top = h; cam.near = 0.1; cam.far = c.reach * 2; cam.updateProjectionMatrix(); }
    c.shadow.bias = -0.00006 * (c.span / 40) * (120 / c.reach); c.shadow.normalBias = texel * (c === this.casters[2] ? 0.5 : 1.4);
    // snap to whole texels so edges never swim
    this.r.set(0, 1, 0).cross(this.dir).normalize(); this.u.copy(this.dir).cross(this.r).normalize();
    const a = Math.round(p.dot(this.r) / texel) * texel, b = Math.round(p.dot(this.u) / texel) * texel, d = p.dot(this.dir);
    this.c.copy(this.r).multiplyScalar(a).addScaledVector(this.u, b).addScaledVector(this.dir, d);
    c.sheet.right.value.copy(this.r).negate(); c.sheet.up.value.copy(this.u); c.sheet.sun.value.copy(this.dir).negate(); c.sheet.span.value = c.span; c.sheet.deep.value = c.reach * 2 - 0.1;
    c.target.position.copy(this.c); c.position.copy(this.c).addScaledVector(this.dir, -c.reach); c.updateMatrixWorld(true); c.target.updateMatrixWorld(true);
  }
  setup(): any {
    return Fn((b: any) => {
      this.setupShadowPosition(b);
      const [far, near, moving] = this.maps, d = positionWorld.sub(this.focus).length();
      const world = mix(float(near), float(far), smoothstep(this.nearR.mul(0.62), this.nearR.mul(0.8), d));
      const seen = world.min(float(moving)).toVar(); (sunlit as any).assign(seen);
      return vec4(mix(float(1), seen, this.strength));
    })();
  }
  dispose() { for (const c of this.casters) { c.removeFromParent(); c.target.removeFromParent(); } this.maps.forEach((m) => m.dispose?.()); super.dispose(); }
}
