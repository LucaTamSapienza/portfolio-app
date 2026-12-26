// One hand of the crew (see crew.ts): builds a pipeline nobody will draw with, so that the system keeps its programs.
interface Order {
  id: number;
  vertex: string;
  fragment: string | null;
  layouts: GPUBindGroupLayoutDescriptor[];
  rest: any;
}
const ready = (async () => {
  const a = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
  if (!a) throw new Error("no card");
  const requiredLimits: Record<string, number> = {};
  for (const k in a.limits) {
    const v = (a.limits as any)[k];
    if (typeof v === "number") requiredLimits[k] = v;
  }
  return a.requestDevice({ requiredFeatures: [...a.features] as GPUFeatureName[], requiredLimits });
})();
const modules = new Map<string, GPUShaderModule>();
let line: Promise<unknown> = ready.catch(() => {});
onmessage = ({ data: o }: MessageEvent<Order>) => {
  line = line.then(async () => {
    try {
      const d = await ready,
        made = (code: string) => {
          let m = modules.get(code);
          if (!m) modules.set(code, (m = d.createShaderModule({ code })));
          return m;
        };
      const layout = d.createPipelineLayout({ bindGroupLayouts: o.layouts.map((l) => d.createBindGroupLayout(l)) }),
        { vertex, fragment, ...rest } = o.rest;
      await d.createRenderPipelineAsync({
        ...rest,
        layout,
        vertex: { ...vertex, module: made(o.vertex) },
        ...(o.fragment ? { fragment: { ...fragment, module: made(o.fragment) } } : {}),
      });
      postMessage({ id: o.id, ok: true });
    } catch (e) {
      postMessage({ id: o.id, ok: false, why: String(e) });
    }
  });
};
