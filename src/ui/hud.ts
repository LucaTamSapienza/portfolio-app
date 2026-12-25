// The few words on screen. Everything here is plain HTML, so it also works before, after and without the 3D.
import { pack } from "../core/pack.ts";
const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;

export class Hud {
  private line = $("#say"); private key = $("#hint"); private dark = $("#veil"); private left = 0; private rest = 0; private queue: { text: string; hold: number }[] = [];
  onAct: (() => void) | null = null;
  constructor() { this.key.addEventListener("click", (e) => { e.stopPropagation(); this.onAct?.(); }); }
  /** One sentence at a time, like the subtitles of a film. */
  say(text: string, hold = 0) { this.queue.push({ text, hold: hold || 1.6 + text.length * 0.062 }); this.next(); }
  hush() { this.queue.length = 0; this.left = 0; this.rest = 0; this.line.classList.remove("on"); }
  private next() {
    if (this.left > 0 || this.rest > 0) return; const q = this.queue.shift(); if (!q) return; this.left = q.hold; this.line.innerHTML = ""; q.text.split("\n").forEach((t, i) => { if (i) this.line.append(document.createElement("br")); this.line.append(t); }); this.line.classList.add("on");
  }
  /** Sentences last in game time, so a film and a slow phone read the same. */
  update(dt: number) { if (this.left > 0 && (this.left -= dt) <= 0) { this.line.classList.remove("on"); this.rest = 0.42; } else if (this.rest > 0 && (this.rest -= dt) <= 0) this.next(); }
  /** What the next touch or key does, if anything. */
  hint(key: string | null, text = "") { const on = key !== null, id = `${key}|${text}`; if (this.key.dataset.id === id) return; this.key.dataset.id = id; this.key.classList.toggle("on", on); if (on) this.key.innerHTML = `${key ? `<kbd>${key}</kbd>` : ""}<span></span>`; if (on) this.key.querySelector("span")!.textContent = text; }
  /** The last frame: the contacts, large. */
  end(on: boolean) { document.body.classList.toggle("ending", on); }
  keys(on: boolean) { $("#keys").classList.toggle("on", on); }
  /** How far the engine is, 0 to 1. */
  progress(k: number) { $("#wait b").style.setProperty("--k", k.toFixed(3)); }
  /** A real frame of a place while the place itself gets ready, or null when it is there. Nobody ever looks at a black page. */
  still(place: string | null, words = "") {
    const s = $("#still"), w = $("#wait"); s.classList.toggle("on", !!place); w.classList.toggle("on", !!place); if (!place) return; if (words) w.firstElementChild!.textContent = words;
    const img = s.querySelector("img")!, to = pack.url(`stills/${place}.webp`); if (img.getAttribute("src") !== to) { s.querySelector("source")!.srcset = pack.url(`stills/${place}-tall.webp`); img.src = to; }
  }
  veil(on: boolean, s = 0.42) { this.dark.style.transitionDuration = `${s}s`; this.dark.classList.toggle("on", on); }
}
