// The few words on screen. Everything here is plain HTML, so it also works before, after and without the 3D.
const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;

export class Hud {
  private line = $("#say"); private key = $("#hint"); private veil = $("#veil"); private timer = 0; private queue: { text: string; hold: number }[] = []; private busy = false;
  onAct: (() => void) | null = null;
  constructor() { this.key.addEventListener("click", (e) => { e.stopPropagation(); this.onAct?.(); }); }
  /** One sentence at a time, like the subtitles of a film. */
  say(text: string, hold = 0) { this.queue.push({ text, hold: hold || 1.6 + text.length * 0.062 }); this.next(); }
  hush() { this.queue.length = 0; clearTimeout(this.timer); this.line.classList.remove("on"); this.busy = false; }
  private next() {
    if (this.busy) return; const q = this.queue.shift(); if (!q) return; this.busy = true; this.line.innerHTML = ""; q.text.split("\n").forEach((t, i) => { if (i) this.line.append(document.createElement("br")); this.line.append(t); }); this.line.classList.add("on");
    this.timer = window.setTimeout(() => { this.line.classList.remove("on"); this.timer = window.setTimeout(() => { this.busy = false; this.next(); }, 420); }, q.hold * 1000);
  }
  /** What the next touch or key does, if anything. */
  hint(key: string | null, text = "") { const on = key !== null, id = `${key}|${text}`; if (this.key.dataset.id === id) return; this.key.dataset.id = id; this.key.classList.toggle("on", on); if (on) this.key.innerHTML = `${key ? `<kbd>${key}</kbd>` : ""}<span></span>`; if (on) this.key.querySelector("span")!.textContent = text; }
  /** The last frame: the contacts, large. */
  end(on: boolean) { document.body.classList.toggle("ending", on); }
  keys(on: boolean) { $("#keys").classList.toggle("on", on); }
  async fade(on: boolean, ms = 420) { this.veil.style.transitionDuration = `${ms}ms`; this.veil.classList.toggle("on", on); await new Promise((r) => setTimeout(r, ms)); }
}
