// Compressed textures that arrive in two steps: a light version to leave with, the sharp one while somebody is already
// riding. It is always the same Texture, so whoever holds it finds it better without being told, and no shader changes.
import type { CompressedTexture } from "three/webgpu";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { pack } from "./pack.ts";

const BASE = "/assets/";
/** The road is two metres from the eye: it gets sharp before anything else. */
const UNDERFOOT = /^tex\/(asphalt|sampietrini)_[cn]|\/marks\.ktx2$/;
/** A room is looked at from one metre, and it is on its way while somebody rides towards it: it comes sharp at once. */
const ROOM = /^sets\//;
/** The decoder. The version is in the address (see vite.config.ts). */
export const DECODER = "/app/basis-2.1.0/";
export class Textures extends KTX2Loader {
  load(url: string, onLoad: (t: CompressedTexture) => void, onProgress?: (e: ProgressEvent) => void, onError?: (e: unknown) => void) {
    if (!url.startsWith(BASE)) {
      super.load(url, onLoad, onProgress, onError);
      return;
    }
    const path = decodeURIComponent(url.slice(BASE.length)),
      soon = pack.stands(path) && !(pack.riding && ROOM.test(path)),
      read = (final: boolean) => pack.get(path, final).then((b) => new Promise<CompressedTexture>((ok, no) => this.parse(b, ok, no)));
    read(!soon)
      .then((t) => {
        if (soon) {
          let gone = false,
            busy = false;
          t.addEventListener("dispose", () => {
            if (!busy) gone = true;
          });
          pack.later(
            async () => {
              if (gone) return;
              const s = await read(true);
              if (gone) return;
              busy = true;
              t.dispose();
              busy = false;
              t.source = s.source;
              t.mipmaps = s.mipmaps;
              t.format = s.format;
              t.minFilter = s.minFilter;
              t.needsUpdate = true;
            },
            UNDERFOOT.test(path),
            path,
          );
        }
        onLoad(t);
      })
      .catch((e) => (onError ?? console.error)(e));
  }
  private open = 0;
  private home: ReturnType<typeof setTimeout> | undefined;
  /** Whoever unpacks the pictures weighs a hundred megabytes, working or not: with nothing to do for a while they go home, and come back when they are called.
   *  Once somebody is riding a phone calls two of them and not four: a tunnel is long enough. */
  async _createTexture(buffer: ArrayBuffer, config = {}) {
    const pool = (this as any).workerPool;
    clearTimeout(this.home);
    pool.setWorkerLimit(pack.small && pack.riding ? 2 : 4);
    this.open++;
    try {
      return await this.unpack(buffer, config);
    } finally {
      if (!--this.open) this.home = setTimeout(() => pool.dispose(), 3000);
    }
  }
  /** Baked light travels in six by six blocks, which three's own reader of the container does not know (scheme 4) and its transcoder does: it goes straight there. */
  private async unpack(buffer: ArrayBuffer, config = {}) {
    const me = this as any,
      v = new DataView(buffer),
      width = v.getUint32(20, true),
      height = v.getUint32(24, true);
    if (v.getUint32(44, true) !== 4) return super["_createTexture"](buffer, config);
    await me.init();
    const e = await me.workerPool.postMessage({ type: "transcode", buffer, taskConfig: config }, [buffer]);
    if (e.data.type === "error") throw new Error(e.data.error);
    Object.assign(e.data.data.faces[0].mipmaps[0], { width, height });
    /* it counts in blocks of six */ return me._createTextureFrom(e.data, {
      faceCount: 1,
      layerCount: 0,
      dataFormatDescriptor: [{ colorPrimaries: 1, transferFunction: 1 }],
    });
  }
}
