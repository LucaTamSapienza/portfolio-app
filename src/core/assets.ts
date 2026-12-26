// Models and textures, fetched once. An asset that does not exist yet is null, and its grey stand-in keeps the place.
import type { Texture, WebGPURenderer } from "three/webgpu";
import { GLTFLoader, type GLTF } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { pack } from "./pack.ts";
import { DECODER, Textures } from "./textures.ts";

export class Assets {
  readonly ktx2: Textures;
  private gltf: GLTFLoader;
  private models = new Map<string, Promise<GLTF | null>>();
  constructor(
    renderer: WebGPURenderer,
    readonly base = "/assets/",
  ) {
    this.ktx2 = new Textures().setTranscoderPath(DECODER).detectSupport(renderer);
    this.gltf = new GLTFLoader().setKTX2Loader(this.ktx2).setMeshoptDecoder(MeshoptDecoder);
  }
  /** True when the file is really there: a dev server answers every address with the page itself. */
  async has(path: string) {
    const known = pack.has(path);
    if (known !== null) return known;
    try {
      const r = await fetch(this.base + path, { method: "HEAD" });
      return r.ok && !/html/.test(r.headers.get("content-type") ?? "html");
    } catch {
      return false;
    }
  }
  /** The close-up versions of a model, which travel on their own (see SPLIT in tools/assets/recipes.mjs). Without parcels they are in the same file. */
  near(name: string) {
    return this.model(pack.has(`${name}_near.glb`) ? `${name}_near.glb` : `${name}.glb`);
  }
  /** The pictures of a model that left before the ride come in half size: the full ones follow, in the same Texture. */
  private sharpen(g: GLTF, dir: string) {
    const j = g.parser.json;
    g.parser.associations.forEach((at, t) => {
      const d = at && (t as Texture).isTexture ? j.textures?.[(at as { textures?: number }).textures ?? -1] : null,
        uri = d && j.images?.[d.extensions?.EXT_texture_webp?.source ?? d.source]?.uri;
      if (!uri || !/webp$/.test(uri) || !pack.stands(dir + uri)) return;
      const tex = t as Texture;
      pack.later(
        async () => {
          const b = await createImageBitmap(new Blob([await pack.get(dir + uri)], { type: "image/webp" }), {
            premultiplyAlpha: "none",
            colorSpaceConversion: "none",
          });
          tex.dispose();
          tex.image = b;
          tex.needsUpdate = true;
        },
        false,
        dir + uri,
      );
    });
  }
  model(path: string): Promise<GLTF | null> {
    let p = this.models.get(path);
    if (!p)
      this.models.set(
        path,
        (p = (async () => {
          const r = await fetch(this.base + path);
          if (!r.ok || /html/.test(r.headers.get("content-type") ?? "html")) return null;
          const dir = path.slice(0, path.lastIndexOf("/") + 1),
            early = !pack.riding,
            g = await this.gltf.parseAsync(await r.arrayBuffer(), this.base + dir);
          if (early) this.sharpen(g, dir);
          return g;
        })().catch((e) => {
          console.warn(`asset ${path}:`, e);
          return null;
        })),
      );
    return p;
  }
  /** The same file opened once more: whoever wears a model keeps it, and some creatures come in two. */
  again(path: string) {
    const was = this.models.get(path);
    this.models.delete(path);
    const p = this.model(path);
    if (was) this.models.set(path, was);
    return p;
  }
}
