// Safari builds shaders one after the other, a third of a second each, and a page can only wait. But every worker has a
// line of its own, and what one of them has built the system hands to the others at once: so a few workers build the
// pipelines side by side, each on a card of its own, and the game then asks for them and finds them done. Eight shaders
// took 2.2 seconds in a row, 0.6 with four workers, and 0.02 when the page asked again. Chrome does this by itself.
type N = any;

const HANDS = 4,
  PATIENCE = 6000;
class Crew {
  private hands: { w: Worker; load: number }[] = [];
  private waiting = new Map<number, () => void>();
  private id = 0;
  private whose = new Map<string, number>();
  /** How many were built elsewhere. */
  built = 0;
  /** As early as possible: a worker needs a moment to wake up. */
  hire() {
    if (!navigator.gpu || !/^Apple/.test(navigator.vendor) || this.hands.length || typeof Worker === "undefined") return;
    try {
      this.hands = Array.from({ length: Math.min(HANDS, Math.max(2, (navigator.hardwareConcurrency || 4) - 1)) }, () => {
        const w = new Worker(new URL("./crew.worker.ts", import.meta.url), { type: "module" });
        w.onmessage = ({ data }) => {
          if (data.ok) this.built++;
          else console.debug("crew:", data.why);
          this.waiting.get(data.id)?.();
        };
        w.onerror = () => {
          this.waiting.forEach((f) => f());
          this.hands = [];
        };
        return { w, load: 0 };
      });
    } catch {
      this.hands = [];
    }
  }
  /** Everybody goes home once the first place is drawn: later places use the same shaders. */
  dismiss() {
    this.waiting.forEach((f) => f());
    this.hands.forEach((h) => h.w.terminate());
    this.hands = [];
  }

  /** From now on the device of the game asks the crew first. */
  join(device: N) {
    if (!this.hands.length || !device) return;
    const code = new WeakMap<object, string>(),
      group = new WeakMap<object, unknown>(),
      list = new WeakMap<object, unknown[]>(),
      { createShaderModule: a, createBindGroupLayout: b, createPipelineLayout: c, createRenderPipelineAsync: d } = device;
    device.createShaderModule = function (o: N) {
      const m = a.call(this, o);
      code.set(m, o.code);
      return m;
    };
    device.createBindGroupLayout = function (o: N) {
      const m = b.call(this, o);
      group.set(m, structuredClone({ entries: [...o.entries] }));
      return m;
    };
    device.createPipelineLayout = function (o: N) {
      const m = c.call(this, o),
        l = [...o.bindGroupLayouts].map((g) => group.get(g));
      if (l.every(Boolean)) list.set(m, l);
      return m;
    };
    device.createRenderPipelineAsync = (o: N) => {
      const vertex = code.get(o.vertex.module),
        fragment = o.fragment ? code.get(o.fragment.module) : null,
        layouts = list.get(o.layout);
      if (!this.hands.length || !vertex || fragment === undefined || !layouts) return d.call(device, o);
      // three lends the same description to every call, so it is copied now
      const plain = (x: N): N => {
          if (Array.isArray(x)) return x.map(plain);
          if (x && typeof x === "object") {
            const r: N = {};
            for (const k in x) if (k !== "module" && k !== "layout" && x[k] !== undefined) r[k] = plain(x[k]);
            return r;
          }
          return x;
        },
        rest = plain(o),
        own = {
          ...o,
          vertex: { ...o.vertex, buffers: plain(o.vertex.buffers ?? []) },
          ...(o.fragment ? { fragment: { ...o.fragment, targets: plain(o.fragment.targets) } } : {}),
        };
      if (o.primitive) own.primitive = plain(o.primitive);
      if (o.depthStencil) own.depthStencil = plain(o.depthStencil);
      if (o.multisample) own.multisample = plain(o.multisample);
      return this.order(vertex, fragment, layouts, rest).then(() => d.call(device, own));
    };
  }
  /** Whoever has met one half of a shader keeps it, so nobody builds it twice. */
  private order(vertex: string, fragment: string | null, layouts: unknown[], rest: unknown) {
    const key = fragment ?? vertex,
      i = this.whose.get(key) ?? this.hands.reduce((m, h, k) => (h.load < this.hands[m].load ? k : m), 0),
      hand = this.hands[i],
      id = this.id++;
    this.whose.set(key, i);
    hand.load += 60 + vertex.length / 200 + (this.whose.size && fragment ? 200 : 0);
    return new Promise<void>((done) => {
      const t = setTimeout(done, PATIENCE);
      this.waiting.set(id, () => {
        clearTimeout(t);
        this.waiting.delete(id);
        done();
      });
      hand.w.postMessage({ id, vertex, fragment, layouts, rest });
    });
  }
}
export const crew = new Crew();
