// Models and textures, fetched once. An asset that does not exist yet is null, and its grey stand-in keeps the place.
import type { WebGPURenderer } from "three/webgpu";
import { GLTFLoader, type GLTF } from "three/addons/loaders/GLTFLoader.js";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

export class Assets {
  readonly ktx2: KTX2Loader; private gltf: GLTFLoader; private models = new Map<string, Promise<GLTF | null>>();
  constructor(renderer: WebGPURenderer, readonly base = "/assets/") {
    this.ktx2 = new KTX2Loader().setTranscoderPath("/basis/").detectSupport(renderer);
    this.gltf = new GLTFLoader().setKTX2Loader(this.ktx2).setMeshoptDecoder(MeshoptDecoder);
  }
  /** True when the file is really there: a dev server answers every address with the page itself. */
  async has(path: string) { try { const r = await fetch(this.base + path, { method: "HEAD" }); return r.ok && !/html/.test(r.headers.get("content-type") ?? "html"); } catch { return false; } }
  model(path: string): Promise<GLTF | null> {
    let p = this.models.get(path);
    if (!p) this.models.set(path, (p = (async () => {
      const r = await fetch(this.base + path); if (!r.ok || /html/.test(r.headers.get("content-type") ?? "html")) return null;
      return this.gltf.parseAsync(await r.arrayBuffer(), this.base + path.slice(0, path.lastIndexOf("/") + 1));
    })().catch((e) => { console.warn(`asset ${path}:`, e); return null; })));
    return p;
  }
  /** The same file opened once more: whoever wears a model keeps it, and some creatures come in two. */
  again(path: string) { const was = this.models.get(path); this.models.delete(path); const p = this.model(path); if (was) this.models.set(path, was); return p; }
}
