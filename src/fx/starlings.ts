// In winter, at sunset, the starlings come back to sleep in Rome and dance over the roofs for half an hour. Thousands of
// birds, none of them on the processor: each one knows from its seed and from the time where it is in the cloud.
import {
  BufferAttribute,
  BufferGeometry,
  DoubleSide,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  MeshBasicNodeMaterial,
  Vector3,
} from "three/webgpu";
import * as TSL from "three/tsl";
import { rng } from "../core/math.ts";

const { Fn, attribute, cameraPosition, cos, cross, float, max, mix, normalize, positionPrevious, sin, smoothstep, uniform, vec3 } =
  TSL as any;
type N = any;

/** One bird, seen from far away: two triangles that share the back. x is the wing, y how far out it is, z the length. */
const BIRD = [0, 0, 0.62, 1, 1, 0.02, 0, 0, -0.38, 0, 0, 0.62, 0, 0, -0.38, -1, 1, 0.02];

export class Starlings {
  readonly mesh: Mesh;
  /** `heart`: the middle of the sky they dance in. `size`: how much larger than life, because a real one is one dot. */
  constructor(heart: Vector3, some = 8000, size = 0.27) {
    const count = Math.round(some * 1.7),
      bird = new BufferGeometry().setAttribute("position", new BufferAttribute(new Float32Array(BIRD), 3)),
      g = new InstancedBufferGeometry(),
      r = rng(1904),
      seed = new Float32Array(count * 4),
      habit = new Float32Array(count * 4);
    for (let i = 0; i < count; i++) {
      // most of them live near the middle, a few stray
      const a = r() * 6.2832,
        z = r() * 2 - 1,
        k = Math.sqrt(1 - z * z),
        d = Math.pow(r(), 0.55) * (r() < 0.06 ? 1.2 + r() * 0.45 : 1);
      seed.set([Math.cos(a) * k * d, z * d, Math.sin(a) * k * d, r() * 6.2832], i * 4);
      habit.set([0.35 + r() * 0.5, 0.3 + r() * 0.5, 8 + r() * 5, 0.8 + r() * 0.45], i * 4);
    }
    g.setAttribute("position", bird.getAttribute("position"));
    g.setAttribute("seed", new InstancedBufferAttribute(seed, 4));
    g.setAttribute("habit", new InstancedBufferAttribute(habit, 4));
    g.instanceCount = count;
    const now = uniform(0) as N,
      before = uniform(0) as N;
    now.onFrameUpdate((f: any) => {
      before.value = now.value;
      return f.time;
    });
    const s = attribute("seed", "vec4") as N,
      h = attribute("habit", "vec4") as N,
      middle = uniform(heart);
    // the shape is an egg that gets longer, pinched, bent and folded by slow waves that run through it
    const where = (t: N): N => {
      const own = vec3(sin(t.mul(h.x).add(s.w)), sin(t.mul(h.y).add(s.w.mul(2.3))), cos(t.mul(h.x.mul(0.8)).add(s.w.mul(1.7)))).mul(0.16),
        a = t.mul(0.16),
        q0 = s.xyz.add(own).toVar(),
        ca = cos(a),
        sa = sin(a),
        q = vec3(q0.x.mul(ca).add(q0.z.mul(sa)), q0.y, q0.z.mul(ca).sub(q0.x.mul(sa))).toVar();
      const long = float(38).add(sin(t.mul(0.21)).mul(10)),
        tall = float(8).add(sin(t.mul(0.31).add(1.1)).mul(3)),
        deep = float(18).add(sin(t.mul(0.17).add(2.2)).mul(6)),
        x = q.x.mul(long).toVar();
      const neck = mix(0.34, 1.12, smoothstep(0, 1, sin(x.mul(0.043).sub(t.mul(0.42)).add(0.6)).abs())).toVar(),
        y = q.y.mul(tall).mul(neck).toVar(),
        z = q.z.mul(deep).mul(neck).toVar(),
        roll = x
          .mul(0.026)
          .mul(sin(t.mul(0.27)))
          .add(sin(t.mul(0.13)).mul(0.9))
          .toVar(),
        cr = cos(roll),
        sr = sin(roll);
      const body = vec3(x, y.mul(cr).sub(z.mul(sr)), z.mul(cr).add(y.mul(sr))).toVar();
      const wave = vec3(
        sin(body.y.mul(0.11).add(t.mul(0.55))).mul(5),
        sin(x.mul(0.062).add(t.mul(0.74)))
          .mul(5.5)
          .add(sin(x.mul(0.021).sub(t.mul(0.38))).mul(7)),
        sin(x.mul(0.05).add(t.mul(0.47)).add(1.3)).mul(8),
      );
      // they keep to the open sky on the left of the road and low over the domes: any higher they were behind his name, further right behind his head
      return body
        .add(wave)
        .add(vec3(sin(t.mul(0.083)).mul(20).add(56), sin(t.mul(0.127).add(0.8)).mul(5).sub(22), cos(t.mul(0.071)).mul(20).sub(26)))
        .add(middle);
    };
    const m = new MeshBasicNodeMaterial({ side: DoubleSide });
    m.name = "starlings";
    m.fog = false; // they are far, but a black dot stays black
    m.positionNode = Fn((_: any, b: any) => {
      const p = attribute("position", "vec3") as N,
        at = where(now).toVar(),
        was = where(now.sub(0.06)).toVar(),
        ahead = normalize(at.sub(was)).toVar(),
        side = normalize(cross(vec3(0, 1, 0), ahead)).toVar(),
        up = cross(ahead, side),
        far = at.sub(cameraPosition).length();
      // a dot smaller than a pixel comes and goes: from very far they are drawn a little larger
      const grown = h.w
          .mul(size)
          .mul(max(1, far.div(260)))
          .toVar(),
        beat = sin(now.mul(h.z).add(s.w)).mul(0.55).add(0.12),
        body = side
          .mul(p.x.mul(cos(beat)))
          .add(up.mul(p.y.mul(sin(beat))))
          .add(ahead.mul(p.z))
          .mul(grown)
          .toVar();
      if (b.needsPreviousData()) positionPrevious.assign(where(before).add(body));
      return at.add(body);
    })();
    m.colorNode = vec3(0.004, 0.004, 0.006);
    this.mesh = new Mesh(g, m);
    this.mesh.name = "starlings";
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = false;
    this.mesh.receiveShadow = false;
    this.mesh.matrixAutoUpdate = false;
  }
}
