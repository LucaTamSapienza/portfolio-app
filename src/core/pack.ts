// How files travel. The game asks for "/assets/tex/asphalt_c.ktx2"; what comes through the wire is something else, smaller,
// with a name that changes when its contents do. tools/assets/build.mjs makes the parcels and writes the list, this opens
// them. Whoever loads something does not need to know: three's loaders and plain `fetch` both end up here.
// While the game is being written there is no list, and every file is simply itself.
import { DefaultLoadingManager } from "three/webgpu";
import { ZSTDDecoder } from "three/addons/libs/zstddec.module.js";
import list from "virtual:pack";

/** File, bytes on the wire, bytes once unpacked (0 when it travels as it is), and for a table written column by column the bytes of a row. */
type Parcel = [file: string, size: number, raw: number, row?: number];
/** Versions of one file, heaviest first, and which one to take: on a computer at first and in the end, on a phone at first and in the end. */
export interface Item {
  v: Parcel[];
  p: [number, number, number, number];
}
/** `first`: what a place needs before the ride, in the order it was asked for, recorded by tools/eyes/asked.mjs. */
export interface PackList {
  files: Record<string, Item>;
  first: Record<string, string[]>;
}

const BASE = "/assets/",
  wire = globalThis.fetch?.bind(globalThis),
  files = list?.files ?? null,
  zstd = new ZSTDDecoder(),
  MIME: Record<string, string> = {
    json: "application/json",
    webp: "image/webp",
    png: "image/png",
    m4a: "audio/mp4",
    ktx2: "image/ktx2",
    glb: "model/gltf-binary",
  };
/** From the name a file travels under to the one the game knows. */
const real = new Map(Object.entries(files ?? {}).flatMap(([path, i]) => i.v.map((v) => [v[0], path] as const)));
const pathOf = (url: string) => {
    const at = url.indexOf(BASE);
    if (at < 0 || /^(blob|data):/.test(url)) return null;
    const u = new URL(url, location.href);
    return u.origin === location.origin && u.pathname.startsWith(BASE) ? logical(decodeURIComponent(u.pathname.slice(BASE.length))) : null;
  },
  logical = (f: string) => real.get(f) ?? f;
/** What comes in a light version at first: the others would have to wait for nothing. */
const TWICE = /\.(ktx2|webp)$/;

/** Back from columns to rows. */
function rows(u: Uint8Array, row: number) {
  const n = u.length / row,
    o = new Uint8Array(u.length);
  for (let k = 0; k < row; k++) for (let i = 0, a = k * n, b = k; i < n; i++, b += row) o[b] = u[a + i];
  return o;
}

class Pack {
  /** Phones take the light versions, and never the others. */
  small = false;
  /** Everything that was asked for, and whether somebody was already riding. */
  readonly asked: { path: string; riding: boolean }[] = [];
  riding = false;
  /** Bytes that were announced and that have arrived: how full the bar is. */
  due = 0;
  here = 0;
  onArrival: ((share: number) => void) | null = null;
  private urgent = 0;
  private early = new Map<string, Promise<ArrayBuffer>>();
  private queue: { job: () => Promise<unknown> | unknown; path?: string }[] = [];
  private open = false;

  private parcel(path: string, final: boolean): Parcel | null {
    const i = files?.[path];
    return i ? i.v[i.p[(this.small ? 2 : 0) + (final ? 1 : 0)]] : null;
  }
  /** Null while nobody knows: without a list one has to go and see. */
  has(path: string): boolean | null {
    return files ? path in files : null;
  }
  /** Where a file really is: for pictures that the page loads by itself. */
  url(path: string) {
    const p = this.parcel(path, true);
    return BASE + (p ? p[0] : path);
  }
  /** True when what comes first is only standing in for something better. */
  stands(path: string) {
    const a = this.parcel(path, false),
      b = this.parcel(path, true);
    return !!a && !!b && a[0] !== b[0];
  }

  private async bring(path: string, final: boolean, hurry: boolean): Promise<ArrayBuffer> {
    const p = this.parcel(path, final),
      r = await wire(BASE + (p ? p[0] : path), { priority: hurry ? "high" : "low" } as RequestInit);
    if (!r.ok || /html/.test(r.headers.get("content-type") ?? "")) throw new Error(`${path}: ${r.status}`);
    const b = await r.arrayBuffer();
    if (!p?.[2]) return b;
    await zstd.init();
    const u = zstd.decode(new Uint8Array(b), p[2]);
    return (p[3] ? rows(u, p[3]) : u).buffer as ArrayBuffer;
  }
  private note(path: string) {
    if (!this.asked.some((a) => a.path === path)) this.asked.push({ path, riding: this.riding });
  }
  /** For a picture that the page fetches by itself, in an <img>. */
  picture(path: string) {
    this.note(path);
    const p = this.parcel(path, this.riding);
    return BASE + (p ? p[0] : path);
  }
  /** The contents of a file, ready to be read. */
  get(path: string, final = true): Promise<ArrayBuffer> {
    this.note(path);
    const k = this.parcel(path, final)?.[0],
      e = k && this.early.get(k);
    if (e) {
      this.early.delete(k);
      return e;
    }
    return this.bring(path, final, !this.riding);
  }
  /** Tools that every texture waits for, sent for before anybody asks. */
  private held = new Map<string, Promise<Response>>();
  hold(...urls: string[]) {
    for (const u of urls) this.held.set(new URL(u, location.href).href, wire(u, { priority: "high" } as RequestInit));
  }
  taken(url: string) {
    const k = new URL(url, location.href).href,
      p = this.held.get(k);
    this.held.delete(k);
    return p;
  }

  /** Sends for everything a place will ask for before the ride, all together: nobody waits for the one before. When somebody is already riding it is
   *  the place at the other end of the tunnel, and what was used once is left out: the browser has it. */
  ahead(place: string) {
    for (const path of list?.first[`${place}|${this.small ? "phone" : "desk"}`] ?? []) {
      const p = this.parcel(path, !TWICE.test(path));
      if (!p || LONE.test(path) || this.early.has(p[0]) || (this.riding && this.asked.some((a) => a.path === path))) continue;
      this.due += p[1];
      const job = this.bring(path, !TWICE.test(path), !this.riding);
      job.then(
        () => {
          this.here += p[1];
          this.onArrival?.(this.here / this.due);
        },
        () => {},
      );
      this.early.set(p[0], job);
    }
  }

  /** Nothing left to bring. */
  get quiet() {
    return this.riding && !this.open && !this.queue.length;
  }
  /** Work for when somebody is already riding: one thing at a time, with room to breathe in between. `path`: the file it will open, so that it can leave before its turn comes. */
  later(job: () => Promise<unknown> | unknown, first = false, path?: string) {
    if (first) this.queue.splice(this.urgent++, 0, { job, path });
    else this.queue.push({ job, path });
    if (this.riding) void this.run();
  }
  /** The same, for whoever needs what the work brings. */
  soon<T>(job: () => Promise<T>) {
    return new Promise<T>((ok, no) => this.later(() => job().then(ok, no), true));
  }
  /** The ride has begun. */
  start() {
    this.riding = true;
    this.early.clear();
    void this.run();
  }
  private async run() {
    if (this.open) return;
    this.open = true;
    for (let j = this.queue.shift(); j; j = this.queue.shift()) {
      this.urgent = Math.max(0, this.urgent - 1);
      // while this one is being unpacked the next three are on the road: far from the server, the wait for the first byte is longer than all the rest
      for (const { path } of this.queue.slice(0, 3)) {
        const p = path && this.parcel(path, true);
        if (!p || this.early.has(p[0])) continue;
        const sent = this.bring(path!, true, false);
        sent.catch(() => {});
        this.early.set(p[0], sent);
      }
      try {
        await j.job();
      } catch (e) {
        console.warn("later:", e);
      }
      if (j.path) this.early.delete(this.parcel(j.path, true)?.[0] ?? "");
      /* nobody wanted it any more */ await new Promise((r) => setTimeout(r, 60));
    }
    this.open = false;
  }
}
export const pack = new Pack();
/** Loaded by an <img>, which asks on its own: sent for ahead of time, they would travel twice. */
const LONE = /^tex\/fabric\/|\.png$/;
// an <img> never comes through `fetch`: under the name the game knows, every picture it asks for is missing once the files have travelled
DefaultLoadingManager.setURLModifier((url) => {
  const p = pathOf(url);
  return p !== null && /\.(webp|png)$/.test(p) ? pack.picture(p) : url;
});

/** Anybody who fetches something of the game gets it unpacked. */
if (wire)
  globalThis.fetch = async (input, init) => {
    const path = pathOf(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
    if (path === null)
      return pack.taken(typeof input === "string" ? input : input instanceof URL ? input.href : input.url) ?? wire(input, init);
    const type = MIME[path.slice(path.lastIndexOf(".") + 1)] ?? "application/octet-stream",
      there = pack.has(path);
    if (there === false) return new Response(null, { status: 404 });
    if (init?.method === "HEAD") return there ? new Response(null, { headers: { "Content-Type": type } }) : wire(input, init);
    try {
      return new Response(await pack.get(path, pack.riding || !TWICE.test(path)), { headers: { "Content-Type": type } });
    } catch (e) {
      console.warn("pack:", e);
      return new Response(null, { status: 404 });
    }
  };
