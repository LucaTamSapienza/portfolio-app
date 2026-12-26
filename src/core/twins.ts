// Materials that do the same sums get the very same shader. three numbers what is in a shader in the order it met it, vertices
// included, so a coat and the arm inside it come out as two programs that differ in the names alone. Every program is a wait
// before the first frame: about a third of a second in Safari. Here names are given again in order of appearance, and what
// only the vertices read goes to the end of the list, where the other half never looks. WebGL pairs the two halves by name,
// so there nothing is touched.
type N = any;

const NAMES = /\b(nodeUniform|nodeVarying|nodeVar|nodeConst|fn)(\d+)(?!\d)/g;
/** Functions are written once and keep the numbers of whoever asked first, so what a function calls its own is named apart. */
const OWN = /\b(?:let|var) (nodeVar\d+|nodeConst\d+)\b/g,
  BLOCK = /^fn [^]*?^\}/gm;
const inside = (code: string) =>
  code.replace(BLOCK, (body) => {
    const own = new Map<string, string>();
    for (const m of body.matchAll(OWN)) if (!own.has(m[1])) own.set(m[1], "own" + own.size);
    return own.size ? body.replace(/\bnode(?:Var|Const)\d+\b/g, (n) => own.get(n) ?? n) : body;
  });
function renamed(code: string) {
  const given = new Map<string, string>(),
    count: Record<string, number> = {};
  return inside(code).replace(NAMES, (was, kind: string) => {
    let n = given.get(was);
    if (!n) given.set(was, (n = kind + (count[kind] = (count[kind] ?? -1) + 1)));
    return n;
  });
}
/** The list of numbers of an object, cut after the last one this half reads. */
const trimmed = (code: string) =>
  code.replace(/struct objectStruct \{\n([^}]*)\n\}/, (whole, list: string) => {
    const rows = list.split("\n");
    let n = rows.length;
    while (n > 1 && code.split(new RegExp(`\\b${rows[n - 1].trim().split(" ")[0]}\\b`)).length < 3) n--;
    return n === rows.length ? whole : `struct objectStruct {\n${rows.slice(0, n).join("\n").replace(/,$/, "")}\n}`;
  });

export function twins(backend: N) {
  if (!backend.isWebGPUBackend) return;
  const make = backend.createNodeBuilder;
  backend.createNodeBuilder = function (...a: N[]) {
    const b = make.apply(this, a),
      write = b.buildCode,
      opaque = b.isOpaque;
    // three writes "and it is solid" in the shader of whatever is not seen through. Nobody reads that number in our pictures
    b.isOpaque = function () {
      return this.material?.userData.look ? false : opaque.call(this);
    };
    b.buildCode = function () {
      const own = this.uniformGroups.object;
      if (own && this.material) {
        const first = new Map<string, number>(this.uniforms.fragment.map((u: N, i: number) => [u.name, i])),
          at = (u: N) => first.get(u.name) ?? 1e6;
        own.uniforms.sort((p: N, q: N) => at(p) - at(q));
      }
      write.call(this);
      if (!this.material) return;
      this.fragmentShader = renamed(trimmed(this.fragmentShader));
      this.vertexShader = renamed(this.vertexShader);
    };
    return b;
  };
}
