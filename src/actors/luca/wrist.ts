// The end of a sleeve. The sleeves came as cut tubes of cloth and the skin under them began exactly where they end, so whoever looked at a hand saw
// two torn edges, one inside the other. Here the forearm goes on into the sleeve, and the sleeve ends in a ribbed cuff that is as thick as wool.
import { BufferAttribute, Matrix4, Vector3, type BufferGeometry, type Material, type Object3D, type SkinnedMesh } from "three/webgpu";
import { smooth } from "../../core/math.ts";

/** Metres along the forearm, 0 at the joint of the wrist: where the cuff begins and ends, and where bare skin is measured. */
const TOP = -0.08,
  END = -0.034,
  BARE = -0.05;
/** Across the cuff, from under the sleeve, over the outside, round the edge and back in: how far along, 0 to 1, how far out of the band that holds it, metres, how light. */
const PROFILE = [
    [0.06, -0.0016, 0.3],
    [0, 0.0006, 0.55],
    [0.07, 0.0021, 0.86],
    [0.5, 0.0026, 1],
    [0.92, 0.0024, 1],
    [1, 0.0008, 0.8],
    [0.985, -0.0012, 0.42],
    [0.72, -0.0022, 0.12],
  ] as const,
  FEW = [1, 3, 5, 7] as const;
interface Arm {
  from: Vector3;
  d: Vector3;
  x: Vector3;
  y: Vector3;
  long: number;
}
const M = new Matrix4(),
  V = new Vector3();

function arm(m: SkinnedMesh, s: string): Arm | null {
  const joint = (n: string) => {
      const i = m.skeleton.bones.findIndex((b) => b.name === n);
      return i < 0 ? null : new Vector3().setFromMatrixPosition(M.copy(m.skeleton.boneInverses[i]).invert());
    },
    from = joint(`lowerarm_${s}`),
    to = joint(`hand_${s}`);
  if (!from || !to) return null;
  const d = to.sub(from),
    long = d.length();
  d.divideScalar(long);
  const x = new Vector3().crossVectors(d, V.set(0, 0, 1)).normalize();
  return { from, d, x, y: new Vector3().crossVectors(d, x), long };
}
/** Along the arm from the wrist, and across it. */
const seen = (a: Arm, p: BufferAttribute, i: number) => {
  V.fromBufferAttribute(p, i).sub(a.from);
  return [V.dot(a.d) - a.long, V.dot(a.x), V.dot(a.y)] as const;
};
const put = (a: Arm, t: number, x: number, y: number) =>
  new Vector3()
    .copy(a.from)
    .addScaledVector(a.d, t + a.long)
    .addScaledVector(a.x, x)
    .addScaledVector(a.y, y);

/** More points for a shape: the ones of `like` again, each somewhere else. */
export class More {
  readonly like: number[] = [];
  readonly at: Vector3[] = [];
  readonly out: Vector3[] = [];
  readonly shade: number[] = [];
  readonly uv: ([number, number] | null)[] = [];
  readonly bones: ([number[], number[]] | null)[] = [];
  readonly turn: (Vector3 | Vector3[] | null)[] = [];
  readonly idx: number[] = [];
  constructor(private g: BufferGeometry) {}
  get next() {
    return this.g.attributes.position.count + this.like.length;
  }
  add(
    like: number,
    at: Vector3,
    out: Vector3,
    shade = 1,
    uv: [number, number] | null = null,
    bones: [number[], number[]] | null = null,
    turn: Vector3 | Vector3[] | null = null,
  ) {
    const i = this.next;
    this.like.push(like);
    this.at.push(at);
    this.out.push(out);
    this.shade.push(shade);
    this.uv.push(uv);
    this.bones.push(bones);
    this.turn.push(turn);
    return i;
  }
  done() {
    const g = this.g,
      n = g.attributes.position.count,
      more = this.like.length;
    if (!more) return;
    const longer = (a: BufferAttribute, write: (o: BufferAttribute, i: number, k: number) => void) => {
      const z = a.itemSize,
        arr = new (a.array.constructor as any)((n + more) * z),
        o = new BufferAttribute(arr, z, a.normalized);
      arr.set((a.array as Float32Array).subarray(0, n * z));
      for (let k = 0; k < more; k++) {
        for (let c = 0; c < z; c++) arr[(n + k) * z + c] = a.array[this.like[k] * z + c];
        write(o, n + k, k);
      }
      return o;
    };
    for (const [name, was] of Object.entries(g.attributes) as [string, BufferAttribute][])
      g.setAttribute(
        name,
        longer(was, (o, i, k) => {
          if (name === "position") o.setXYZ(i, ...this.at[k].toArray());
          else if (name === "normal") o.setXYZ(i, ...this.out[k].toArray());
          else if (name === "uv" && this.uv[k]) o.setXY(i, ...this.uv[k]!);
          else if (name === "color") {
            const s = this.shade[k];
            for (let c = 0; c < 3; c++) o.setComponent(i, c, o.getComponent(i, c) * s);
          } else if (name === "skinIndex" && this.bones[k]) this.bones[k]![0].forEach((v, c) => o.setComponent(i, c, v));
          else if (name === "skinWeight" && this.bones[k]) this.bones[k]![1].forEach((v, c) => o.setComponent(i, c, v));
        }),
      );
    for (const kind of ["position", "normal"] as const) {
      const l = g.morphAttributes[kind];
      if (l)
        g.morphAttributes[kind] = l.map((was, nth) => {
          const z = was.itemSize,
            o = new BufferAttribute(new Float32Array((n + more) * z), z);
          for (let i = 0; i < n; i++) for (let c = 0; c < z; c++) o.setComponent(i, c, was.getComponent(i, c));
          for (let k = 0; k < more; k++) {
            const all = this.turn[k],
              t = Array.isArray(all) ? all[nth] : all;
            if (t && kind === "position") o.setXYZ(n + k, t.x, t.y, t.z);
          }
          return o;
        });
    }
    const I = g.index!.array,
      all = n + more > 65535 ? new Uint32Array(I.length + this.idx.length) : new Uint16Array(I.length + this.idx.length);
    all.set(I);
    all.set(this.idx, I.length);
    g.setIndex(new BufferAttribute(all, 1));
  }
}

/** His skin, and not the one of the cat in his backpack, who has a body and two hands of her own. */
const skinOf = (o: Object3D) => {
  let b: SkinnedMesh | null = null;
  o.traverse((c) => {
    const m = c as SkinnedMesh;
    if (m.isSkinnedMesh && m.name === "body" && m.skeleton.bones.some((q) => q.name === "lowerarm_l")) b = m;
  });
  return b as SkinnedMesh | null;
};

/** The forearm goes on inside the sleeve, five centimetres past where it was cut. */
export function forearms(o: Object3D) {
  const m = skinOf(o);
  if (!m) return;
  const g = m.geometry,
    P = g.attributes.position as BufferAttribute,
    I = g.index!.array,
    all = new Map<string, number>(),
    id = new Int32Array(P.count),
    edge = new Map<string, [number, number] | null>(),
    more = new More(g);
  for (let i = 0; i < P.count; i++) {
    const key = `${Math.round(P.getX(i) * 2e4)},${Math.round(P.getY(i) * 2e4)},${Math.round(P.getZ(i) * 2e4)}`;
    let k = all.get(key);
    if (k === undefined) all.set(key, (k = all.size));
    id[i] = k;
  }
  for (let i = 0; i < I.length; i += 3)
    for (let k = 0; k < 3; k++) {
      const a = I[i + k],
        b = I[i + ((k + 1) % 3)],
        key = id[a] < id[b] ? `${id[a]},${id[b]}` : `${id[b]},${id[a]}`;
      edge.set(key, edge.has(key) ? null : [a, b]);
    }
  for (const s of ["l", "r"]) {
    const a = arm(m, s);
    if (!a) continue;
    const rim = [...edge.values()].filter(
      (e): e is [number, number] =>
        !!e &&
        e.every((i) => {
          const [t, x, y] = seen(a, P, i);
          return t < 0 && t > -0.07 && Math.hypot(x, y) < 0.06;
        }),
    );
    if (!rim.length) continue;
    let cx = 0,
      cy = 0;
    for (const [i] of rim) {
      const q = seen(a, P, i);
      cx += q[1] / rim.length;
      cy += q[2] / rim.length;
    }
    const rings = new Map<number, number[]>(),
      ring = (i: number) => {
        let r = rings.get(i);
        if (!r) {
          const [t, x, y] = seen(a, P, i),
            out = new Vector3()
              .addScaledVector(a.x, x - cx)
              .addScaledVector(a.y, y - cy)
              .normalize();
          rings.set(
            i,
            (r = [
              i,
              ...[
                [-0.052, 0.97],
                [-0.085, 0.93],
              ].map(([to, k]) => more.add(i, put(a, Math.min(to, t - 0.004), cx + (x - cx) * k, cy + (y - cy) * k), out)),
            ]),
          );
        }
        return r;
      };
    for (const [i, j] of rim) {
      const p = ring(i),
        q = ring(j);
      for (let k = 0; k < 2; k++) more.idx.push(q[k], p[k], p[k + 1], q[k], p[k + 1], q[k + 1]);
    }
  }
  more.done();
}

/** `o`: the clothes. `him`: whoever wears them, for the wrist inside. Shapes that change are still in the drawer of the geometry: call it before Fold takes them. */
export function ribs(o: Object3D, him: Object3D) {
  const skin = skinOf(him);
  if (!skin) return;
  const S = skin.geometry.attributes.position as BufferAttribute;
  o.traverse((c) => {
    const m = c as SkinnedMesh;
    if (!m.isSkinnedMesh || !/^knit/.test((m.material as Material).name)) return;
    const g = m.geometry,
      P = g.attributes.position as BufferAttribute,
      J = g.attributes.skinIndex,
      W = g.attributes.skinWeight,
      T = g.morphAttributes.position ?? [],
      more = new More(g),
      rich = P.count > 4000,
      N = rich ? 64 : 14,
      rows = rich ? PROFILE.map((_, i) => i) : FEW;
    for (const s of ["l", "r"]) {
      const a = arm(m, s),
        b = arm(skin, s);
      if (!a || !b) continue;
      const near: [number, number, number, number][] = [],
        bare: [number, number][] = [];
      for (let i = 0; i < P.count; i++) {
        const [t, x, y] = seen(a, P, i);
        if (t > TOP - 0.03 && t < 0.03 && Math.hypot(x, y) < 0.075) near.push([i, t, x, y]);
      }
      for (let i = 0; i < S.count; i++) {
        const [t, x, y] = seen(b, S, i);
        if (t > BARE && t < END + 0.01 && Math.hypot(x, y) < 0.05) bare.push([x, y]);
      }
      if (near.length < 6 || bare.length < 6) continue;
      const cx = bare.reduce((v, q) => v + q[0], 0) / bare.length,
        cy = bare.reduce((v, q) => v + q[1], 0) / bare.length;
      // a rubber band around the wrist and what is left of the sleeve: its distance from the middle, all the way round
      const inside = [
          ...bare.map(([x, y]) => [x - cx, y - cy, 0.0024] as const),
          ...near.filter((q) => q[1] > END - 0.012).map(([, , x, y]) => [(x - cx) * 0.94, (y - cy) * 0.94, 0] as const),
        ],
        band = (w: number) => {
          let r = 0;
          for (const [x, y, e] of inside) r = Math.max(r, x * Math.cos(w) + y * Math.sin(w) + e);
          return r;
        };
      const by = new Map<number, number>(),
        turn = T.map(() => new Vector3());
      let count = 0;
      for (const [i, t] of near)
        if (t > TOP + 0.02) {
          for (let k = 0; k < 4; k++) by.set(J.getComponent(i, k), (by.get(J.getComponent(i, k)) ?? 0) + W.getComponent(i, k));
          T.forEach((t, k) => turn[k].add(V.fromBufferAttribute(t as BufferAttribute, i)));
          count++;
        }
      /* a cuff slides along the arm and does nothing else: never into it, and never past where there is skin inside */ turn.forEach(
        (t) => {
          t.divideScalar(Math.max(1, count));
          if (T.length > 1) t.copy(V.copy(a.d).multiplyScalar(Math.min(0, Math.max(-0.009, t.dot(a.d)))));
        },
      );
      const top = [...by].sort((p, q) => q[1] - p[1]).slice(0, 4),
        sum = top.reduce((v, q) => v + q[1], 0),
        bones: [number[], number[]] = [[0, 1, 2, 3].map((k) => top[k]?.[0] ?? 0), [0, 1, 2, 3].map((k) => (top[k]?.[1] ?? 0) / sum)],
        like = near.reduce((p, q) => (Math.abs(q[1] - (TOP - 0.01)) < Math.abs(p[1] - (TOP - 0.01)) ? q : p))[0];
      // the sleeve goes into the cuff, and what stuck out of it is folded back
      for (const [i, t, x, y] of near) {
        const r = Math.hypot(x - cx, y - cy) || 1,
          w = Math.atan2(y - cy, x - cx),
          k = smooth(TOP - 0.006, TOP + 0.008, t);
        if (!k) continue;
        const most = band(w) - 0.0012,
          to = r + (Math.min(r, most) - r) * k,
          at = put(a, Math.min(t, END - 0.006), cx + ((x - cx) / r) * to, cy + ((y - cy) / r) * to);
        P.setXYZ(i, at.x, at.y, at.z);
        if (T.length > 1)
          T.forEach((q, n) => {
            V.fromBufferAttribute(q as BufferAttribute, i).lerp(turn[n], k);
            q.setXYZ(i, V.x, V.y, V.z);
          });
      }
      const first = more.next;
      for (const row of rows) {
        const [u, off, light] = PROFILE[row],
          up = rich ? PROFILE[Math.max(0, row - 1)] : PROFILE[Math.max(0, row - 2)],
          down = rich ? PROFILE[Math.min(PROFILE.length - 1, row + 1)] : PROFILE[Math.min(PROFILE.length - 1, row + 2)],
          along = (down[0] - up[0]) * (END - TOP),
          across = down[1] - up[1],
          l = Math.hypot(along, across) || 1;
        for (let j = 0; j <= N; j++) {
          const w = (j / N) * Math.PI * 2,
            rib = rich && row > 1 && row < 6 ? (j % 2 ? 1 : 0) : 0.5,
            r = band(w) * (1.035 - 0.06 * u) + off - (rib ? 0 : 0.0009),
            out = new Vector3()
              .addScaledVector(a.x, Math.cos(w))
              .addScaledVector(a.y, Math.sin(w))
              .multiplyScalar(along / l)
              .addScaledVector(a.d, -across / l)
              .normalize();
          more.add(
            like,
            put(a, TOP + (END - TOP) * u, cx + Math.cos(w) * r, cy + Math.sin(w) * r),
            out,
            light * (rich ? (rib ? 1 : row > 1 && row < 6 ? 0.6 : 1) : 0.85),
            [(w * 0.03) / 4, (u * 0.046) / 4],
            bones,
            T.length ? turn : null,
          );
        }
      }
      for (let k = 0; k < rows.length - 1; k++)
        for (let j = 0; j < N; j++) {
          const p = first + k * (N + 1) + j,
            q = p + N + 1;
          more.idx.push(p, p + 1, q, p + 1, q + 1, q);
        }
    }
    P.needsUpdate = true;
    more.done();
  });
}

/** From three metres a hand is a mitten: what tells four fingers apart is the dark between them, and the knuckles, which are redder. Written on the points of his skin. */
export function knuckles(o: Object3D) {
  const m = skinOf(o);
  if (!m) return;
  const { position: P, normal: N, color: C, skinIndex: J, skinWeight: W } = m.geometry.attributes as Record<string, BufferAttribute>;
  if (!C) return;
  const bones = m.skeleton.bones.map((b) => b.name),
    rest = (n: string) => new Vector3().setFromMatrixPosition(M.copy(m.skeleton.boneInverses[bones.indexOf(n)]).invert());
  for (const s of ["l", "r"]) {
    if (!bones.includes(`index_01_${s}`)) continue;
    const across = rest(`pinky_01_${s}`)
        .sub(rest(`index_01_${s}`))
        .normalize(),
      roots = ["index", "middle", "ring", "pinky"].map((f) => rest(`${f}_01_${s}`)),
      joints = ["index", "middle", "ring", "pinky"].flatMap((f) => [1, 2, 3].map((k) => rest(`${f}_0${k}_${s}`))),
      last = ["index", "pinky"],
      back = new Vector3().crossVectors(
        across,
        rest(`middle_01_${s}`)
          .sub(rest(`hand_${s}`))
          .normalize(),
      ),
      n = new Vector3();
    for (let i = 0; i < P.count; i++) {
      let best = 0,
        bone = "";
      for (let k = 0; k < 4; k++)
        if (W.getComponent(i, k) > best) {
          best = W.getComponent(i, k);
          bone = bones[J.getComponent(i, k)];
        }
      const f = /^(index|middle|ring|pinky|hand|thumb)(?:_0(\d))?_([lr])$/.exec(bone);
      if (!f || f[3] !== s) continue;
      V.fromBufferAttribute(P, i);
      n.fromBufferAttribute(N, i).normalize();
      const side = n.dot(across),
        open = (f[1] === last[0] && side < 0) || (f[1] === last[1] && side > 0),
        palm = Math.abs(n.dot(back)),
        web = f[1] === "hand" ? 0 : Math.min(...roots.map((r) => r.distanceTo(V))),
        near = Math.min(...joints.map((r) => r.distanceTo(V)));
      const between = f[1] === "hand" || f[1] === "thumb" || open ? 0 : smooth(0.35, 0.85, Math.abs(side)),
        dark = 1 - 0.62 * between * (1 - 0.3 * smooth(0.03, 0.07, web)),
        red = 0.55 * smooth(0.019, 0.008, near) * smooth(0.3, 0.8, palm) + 0.35 * smooth(0.014, 0.004, near);
      C.setXYZ(
        i,
        C.getX(i) * dark,
        C.getY(i) * dark * (1 - 0.2 * red) * (1 - 0.12 * between),
        C.getZ(i) * dark * (1 - 0.22 * red) * (1 - 0.18 * between),
      );
    }
  }
  C.needsUpdate = true;
}
