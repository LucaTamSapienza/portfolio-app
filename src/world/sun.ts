// One sun, three shadow maps: the whole place drawn once, a sharper piece around the rider redrawn every few metres,
// and a small one every frame for whatever moves. Buildings cost nothing per frame and the scooter still gets a crisp shadow.
import { DirectionalLight, Object3D, ShadowBaseNode, Vector2, Vector3 } from "three/webgpu";
import { Fn, If, dFdx, dFdy, float, max, mix, positionWorld, property, shadow, smoothstep, uniform, vec4 } from "three/tsl";
import { knob } from "../core/family.ts";
import { alone } from "../core/grain.ts";
import { DISC, Sheet, penumbra, plain, stepX, stepY } from "./penumbra.ts";
import { past, stripes, within } from "./slats.ts";

/** Things that never move cast into the first two maps, things that move into the third; puddles show everything that is not wet itself.
 *  `userData.unseen` keeps something out of all of them, `userData.shadeOnly` out of every picture: only its shadow is there. */
export const STATIC = 1,
  MOVING = 2,
  MIRRORED = 3;
/** Of what never moves, the part that the paint and the puddles of a phone show: houses, roads and hills, without kerbs and window sills. */
export const BIG = 4;
/** The same without what is wet: a mirror that looks into itself shows nothing. */
export const DRY = 5;
/** Crowns of trees, for the paint of the scooter: it wants houses and pines, not door bells. */
export const CROWNS = 7;
/** Too small to be missed in a puddle: door bells, wires, and whatever stands so far away that it is drawn with a handful of triangles. A lamp is never one of them. */
const speck = (o: any) =>
  /^pieces:tiny/.test(o.name) || (o.parent?.name === "furniture" && /_lod1$/.test(o.name) && !/lamp|light/.test(o.name));
const trinket = (o: any) => {
  if (!o.isMesh) return true;
  if (
    /^(pieces:|parked_|trees|farb|square|students|bicycles|life)|\|(sill|kerb|slab|decal|net|veil)$/.test(o.name) ||
    o.parent?.name === "furniture"
  )
    return true;
  if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
  return o.geometry.boundingSphere.radius < 2.5;
};
const wet = (o: any) => [o.material].flat().some((m: any) => m?.userData?.wet);
const join = (o: Object3D, layer: number) =>
  o.traverse((c) => {
    if (c.userData.unseen) return;
    if (c.userData.shadeOnly) {
      c.layers.set(layer);
      return;
    }
    c.layers.enable(layer);
    if (/^trees/.test(c.name)) c.layers.enable(CROWNS);
    if (!wet(c) && !speck(c)) c.layers.enable(MIRRORED);
    if (layer === STATIC && !trinket(c)) {
      c.layers.enable(BIG);
      if (!wet(c)) c.layers.enable(DRY);
    }
  });
export const asStatic = (o: Object3D) => join(o, STATIC);
export const asMoving = (o: Object3D) => join(o, MOVING);
/** So far away that nobody can tell it is there: it leaves every picture and keeps the shadow that was drawn for it. */
export const away = (o: Object3D, far: boolean) =>
  o.traverse((c) => {
    const d = c.userData;
    if (far) {
      d.near ??= c.layers.mask;
      c.layers.mask &= 1 << STATIC;
    } else if (d.near !== undefined) {
      c.layers.mask = d.near;
      delete d.near;
    }
  });

/** 0 to 1: how much of the sun this point sees. Written while the light of the sun is worked out, for whoever comes after. */
export const sunlit = property("float", "SunLit");
/** In a room, whose sun is painted on the walls: how much of that sun gets past whoever stands in its way. */
export const kept = property("float", "SunKept");

/** The lowest floor of any place, in metres. */
const LOW = -4;

/** `span`: metres across and up. A sun seven degrees high sees four hundred metres of road as fifty: a square map would be spent on nothing, and every
 *  point of it would lie a metre long on the asphalt, a comb along each edge. */
class Caster extends Object3D {
  sheet = new Sheet();
  target = new Object3D();
  castShadow = true;
  shadow: any = null;
  span = new Vector2(10, 10);
  reach = 60;
  color: any = null;
  type = "SunCaster";
}

export class SunShadow extends ShadowBaseNode {
  readonly casters: Caster[] = [];
  private maps: any[] = [];
  private strength = uniform(1);
  /** 1 by night: a floodlight has the maps of the sun, and nobody reads the one of the whole place. */ private lent = uniform(0);
  private own: number;
  /** Is there anything to look for? By night, under the storm and in a tunnel three maps would be asked, at every point of the road, about a sun that is not there. */
  private awake = uniform(1);
  private dir = new Vector3(0, -1, 0);
  private at = new Vector3(1e9, 0, 0);
  private r = new Vector3();
  private u = new Vector3();
  private c = new Vector3();
  private m = new Vector3();
  constructor(
    readonly sun: DirectionalLight,
    o: {
      far: number;
      near: number;
      moving: number;
      nearSpan: number;
      movingSpan: number;
      /** Edges as soft as the distance asks. */ soft?: boolean;
    },
  ) {
    super(sun);
    this.own = o.nearSpan;
    for (const [size, span, layer] of [
      [o.far, 400, STATIC],
      [o.near, o.nearSpan, STATIC],
      [o.moving, o.movingSpan, MOVING],
    ] as const) {
      const c = new Caster(),
        s = sun.shadow.clone() as any;
      c.shadow = s;
      c.span.set(span, span);
      s.shadowNode = undefined;
      s.mapSize.set(size, size);
      s.camera.layers.set(layer);
      s.autoUpdate = false;
      s.needsUpdate = true;
      c.name = `sun-${span}`;
      // the first sun comes over a roof a hundred and fifty metres away: that edge, on the road, is ten steps long and not a line
      s.filterNode = !o.soft
        ? plain(c.sheet)
        : penumbra(
            c.sheet,
            layer === MOVING
              ? { looks: 5, taps: 12, widest: 0.09, still: true }
              : { looks: alone() ? 8 : 6, taps: alone() ? 20 : span === 400 ? 12 : 10, widest: 0.85 },
          );
      if (span === 400) c.sheet.least.value = 3.2;
      this.casters.push(c);
      this.maps.push(shadow(c as any, s));
    }
  }
  attach(parent: Object3D) {
    for (const c of this.casters) parent.add(c, c.target);
  }
  set intensity(v: number) {
    this.strength.value = v;
  }
  /** Told every frame how strong the sun is. A floodlight that has its maps, or a room, counts as one. */
  set power(v: number) {
    this.awake.value = v > 1e-4 || this.lent.value || this.inside ? 1 : 0;
  }
  /** How wide the sun is in this air, for its shadows. */
  set disc(v: number) {
    for (const c of this.casters) c.sheet.disc.value = v;
  }
  /** Call when the place or the hour changes. `bounds`: x0, z0, x1, z1 of the place; `tall`: metres of its highest wall that can stand in a shadow. */
  aim(toward: Vector3, bounds: readonly number[], tall: number, reach: number) {
    this.dir.copy(toward).normalize().negate();
    this.r.set(0, 1, 0).cross(this.dir).normalize();
    this.u.copy(this.dir).cross(this.r).normalize();
    // the far map is as large as the place looks from the sun, and not a metre more
    const f = this.casters[0],
      lo = new Vector2(1e9, 1e9),
      hi = new Vector2(-1e9, -1e9),
      [x0, z0, x1, z1] = bounds;
    for (const x of [x0, x1])
      for (const y of [LOW, tall])
        for (const z of [z0, z1]) {
          this.m.set(x, y, z);
          const a = this.m.dot(this.r),
            b = this.m.dot(this.u);
          lo.set(Math.min(lo.x, a), Math.min(lo.y, b));
          hi.set(Math.max(hi.x, a), Math.max(hi.y, b));
        }
    f.span.subVectors(hi, lo).addScalar(4);
    f.reach = reach;
    this.put(
      f,
      this.m
        .set((x0 + x1) / 2, 0, (z0 + z1) / 2)
        .addScaledVector(this.r, (lo.x + hi.x) / 2 - this.m.dot(this.r))
        .addScaledVector(this.u, (lo.y + hi.y) / 2 - this.m.dot(this.u)),
    );
    // the near one follows whoever rides: as wide as it was, as high as the street and its houses
    const n = this.casters[1],
      up = Math.abs(this.u.y),
      flat = Math.sqrt(1 - up * up);
    this.lent.value = 0;
    n.span.x = this.own;
    n.span.y = Math.min(n.span.x, n.span.x * 0.8 * flat + (tall + 4) * up);
    n.reach = reach;
    this.lift = Math.max(0, (n.span.y - n.span.x * 0.8 * flat) / 2 - 4 * up);
    this.casters[2].reach = 26;
    this.at.set(1e9, 0, 0);
    f.shadow.needsUpdate = true;
  }
  /** By night the sun is not there and its maps would lie idle: a row of floodlights can have them. `toward`: where the one in front of the rider hangs. It turns
   *  as he rides past, and whoever stands within `wide` metres throws a shadow away from it, sharp at the shoes and as soft at the end as a lamp `disc` metres wide a metre away makes it. */
  flood(toward: Vector3, wide: number, disc: number) {
    const n = this.casters[1];
    this.lent.value = 1;
    this.dir.copy(toward).normalize().negate();
    this.r.set(0, 1, 0).cross(this.dir).normalize();
    this.u.copy(this.dir).cross(this.r).normalize();
    const up = Math.abs(this.u.y),
      flat = Math.sqrt(1 - up * up);
    n.span.set(wide, wide * flat + 5 * up);
    n.reach = wide;
    this.lift = 0;
    this.disc = disc;
    this.at.set(1e9, 0, 0);
  }
  /** Metres that the near map looks above the head of the rider: under the road there is nothing to see. */
  private lift = 0;
  refresh() {
    this.at.set(1e9, 0, 0);
    this.casters[0].shadow.needsUpdate = true;
  }
  private street = new Vector3();
  private haze = DISC;
  /** Inside a room only what moves throws a shadow, away from the sun of that room. Null: back in the street, whose maps have not changed. */
  room(toward: Vector3 | null) {
    if (toward) {
      if (!this.inside) {
        this.street.copy(this.dir);
        this.haze = this.casters[2].sheet.disc.value as number;
      }
      this.dir.copy(toward).negate();
      this.casters[2].sheet.disc.value = 0.004;
    } else if (this.inside) {
      this.dir.copy(this.street);
      this.casters[2].sheet.disc.value = this.haze;
    }
    this.inside = !!toward;
  }
  private inside = false;
  /** Metres covered by the map of what moves: tight while riding, wider when somebody walks around. */
  set moving(m: number) {
    this.casters[2].span.set(m, m);
  }
  /** Every frame, with the point the eye cares about. */
  follow(p: Vector3) {
    const n = this.casters[1],
      d = this.m.subVectors(p, this.at);
    if (this.inside) {
      /* the street is not in the picture */
    } else if (Math.abs(d.dot(this.r)) > n.span.x * 0.1 || Math.abs(d.dot(this.u)) > n.span.y * 0.08 || d.lengthSq() > 3600) {
      this.at.copy(p);
      this.put(n, this.m.copy(p).addScaledVector(this.u, this.lift));
      n.shadow.needsUpdate = true;
      this.centre.value.copy(this.c);
    }
    this.put(this.casters[2], p);
    this.heart.value.copy(this.c);
    this.casters[2].shadow.needsUpdate = true;
  }
  private centre = uniform(new Vector3());
  /** The middle of the map of what moves. */ private heart = uniform(new Vector3());
  private put(c: Caster, p: Vector3) {
    const cam = c.shadow.camera,
      w = c.span.x / 2,
      h = c.span.y / 2,
      size = c.shadow.mapSize.width,
      tx = c.span.x / size,
      ty = c.span.y / size,
      texel = Math.max(tx, ty);
    if (cam.right !== w || cam.top !== h || cam.far !== c.reach * 2) {
      cam.left = -w;
      cam.right = w;
      cam.bottom = -h;
      cam.top = h;
      cam.near = 0.1;
      cam.far = c.reach * 2;
      cam.updateProjectionMatrix();
    }
    c.shadow.bias = -0.00018 * (Math.max(c.span.x, c.span.y) / c.reach);
    c.shadow.normalBias = texel * (c === this.casters[2] ? 0.5 : 1.4);
    // snap to whole texels so edges never swim
    this.r.set(0, 1, 0).cross(this.dir).normalize();
    this.u.copy(this.dir).cross(this.r).normalize();
    const a = Math.round(p.dot(this.r) / tx) * tx,
      b = Math.round(p.dot(this.u) / ty) * ty,
      d = p.dot(this.dir);
    this.c.copy(this.r).multiplyScalar(a).addScaledVector(this.u, b).addScaledVector(this.dir, d);
    c.sheet.right.value.copy(this.r).negate();
    c.sheet.up.value.copy(this.u);
    c.sheet.sun.value.copy(this.dir).negate();
    c.sheet.span.value.copy(c.span);
    c.sheet.deep.value = c.reach * 2 - 0.1;
    c.target.position.copy(this.c);
    c.position.copy(this.c).addScaledVector(this.dir, -c.reach);
    c.updateMatrixWorld(true);
    c.target.updateMatrixWorld(true);
  }
  setup(): any {
    return Fn((b: any) => {
      this.setupShadowPosition(b);
      (stepX as any).assign(dFdx(positionWorld));
      (stepY as any).assign(dFdy(positionWorld));
      const [far, near, moving] = this.maps,
        wide = this.casters[1].sheet,
        tight = this.casters[2].sheet,
        seen = float(1).toVar() as any;
      /** 0 in the middle of a sheet, 1 at its edge. */
      const out = (at: any, o: Sheet) => {
        const d = positionWorld.sub(at),
          half = (o.span as any).mul(0.5);
        return max(d.dot(o.right).abs().div(half.x), d.dot(o.up).abs().div(half.y));
      };
      // three maps, and most of a picture needs one: each is asked only where it has something to say
      If((this.awake as any).greaterThan(0.5), () => {
        const stood = float(1).toVar() as any,
          bare = knob(1, (l: any) => (l.bake ? 0 : 1)) as any;
        If(out(this.heart, tight).lessThan(1.01), () => {
          stood.assign(moving);
        });
        // In a room the maps of the street know nothing: the blinds decide, and whoever stands in between. What is painted already gets no second sun, only the shadow.
        If(within.greaterThan(0.5), () => {
          const s = (stripes as any)().toVar();
          stood.assign(stood.min(past(tight.sun)));
          (kept as any).assign(stood);
          seen.assign(s.min(stood).mul(bare));
        }).Else(() => {
          const k = smoothstep(0.76, 0.94, out(this.centre, wide)).toVar() as any;
          If(k.lessThan(1), () => {
            seen.assign(near);
          });
          If(k.greaterThan(0), () => {
            const f = float(1).toVar() as any;
            If((this.lent as any).lessThan(0.5), () => {
              f.assign(far);
            });
            seen.assign(mix(seen, f, k));
          });
          seen.assign(seen.min(stood));
        });
      });
      (sunlit as any).assign(seen);
      return vec4(mix(float(1), seen, this.strength));
    })();
  }
  dispose() {
    for (const c of this.casters) {
      c.removeFromParent();
      c.target.removeFromParent();
    }
    this.maps.forEach((m) => m.dispose?.());
    super.dispose();
  }
}
