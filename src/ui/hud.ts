// The few words on screen. Everything here is plain HTML, so it also works before, after and without the 3D.
import type { Input } from "../core/input.ts";
import { pack } from "../core/pack.ts";
const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;

/** What the page has to know of the ride. */
export interface Ride {
  /** Wheels are turning, or a scene is on. */ away: boolean;
  auto: boolean;
  /** Somebody may need to be told how. */ lost: boolean;
  /** The button that rides alone makes sense now. */ free: boolean;
  sound: boolean;
  /** The work is all around him already: the button that leads to it becomes a list. */ there: boolean;
  /** Light behind the two corners at the top, 0 to 1. */ sky: readonly [number, number];
}

export class Hud {
  private line = $("#say");
  private key = $("#hint");
  private dark = $("#veil");
  private left = 0;
  private rest = 0;
  private queue: { text: string; hold: number }[] = [];
  private body = document.body.classList;
  private dot = $("#mark");
  private me = $<HTMLButtonElement>("#me");
  private ride = $<HTMLButtonElement>("#auto");
  private noise = $("#to-sound");
  private ring = $("#grip");
  private shade = $("#shade");
  private out = $<HTMLButtonElement>("#leave");
  private small = matchMedia("(max-width: 640px), (max-height: 480px)");
  private was = "";
  private sky = [-1, -1];
  private t = 0;
  private marked = "";
  /** When the light that was on another thing has gone out. */ private unlit = 0;
  private work = $("#to-colosseum span");
  private open = false;
  private over = false;
  onAct: (() => void) | null = null;
  onAuto: (() => void) | null = null;
  constructor() {
    this.key.addEventListener("click", (e) => {
      e.stopPropagation();
      this.onAct?.();
    });
    this.ride.addEventListener("click", () => this.onAuto?.());
    this.me.addEventListener("click", () => {
      this.open = !this.open;
      this.was = "";
    });
  }
  /** Asked at every step, writes only what has changed. */
  state(r: Ride, input: Input) {
    if (!r.away) this.open = false; // standing still everything is open already
    const id = [r.away, r.auto, r.lost, r.free, r.sound, r.there, this.open, this.over, input.touch, this.small.matches].join();
    if (id !== this.was) {
      this.was = id;
      const b = this.body,
        shut = r.away && !this.open && !this.over && this.small.matches;
      b.toggle("touch", input.touch);
      b.toggle("away", shut);
      b.toggle("auto", r.auto);
      b.toggle("lost", r.lost);
      b.toggle("free", r.free);
      this.me.disabled = !r.away || !this.small.matches;
      this.me.setAttribute("aria-expanded", String(!shut));
      this.ride.querySelector("span")!.textContent = r.auto ? "Take the handlebars" : "Back to autopilot";
      this.work.textContent = r.there ? " as a list" : ", at the Colosseum";
      this.noise.setAttribute("aria-pressed", String(r.sound));
      this.noise.querySelector("span")!.textContent = r.sound ? "Turn sound off" : "Turn sound on";
    }
    for (const k of [0, 1])
      if (Math.abs(r.sky[k] - this.sky[k]) > 0.02) {
        this.sky[k] = r.sky[k];
        this.shade.style.setProperty(k ? "--r" : "--l", r.sky[k].toFixed(2));
      }
    const f = input.thumb,
      on = !!f?.on;
    this.ring.classList.toggle("on", on);
    if (!f || !on) return;
    this.ring.style.transform = `translate(${f.x0.toFixed(1)}px, ${f.y0.toFixed(1)}px)`;
    (this.ring.firstElementChild as HTMLElement).style.transform = `translate(${(f.x - f.x0).toFixed(1)}px, ${(f.y - f.y0).toFixed(1)}px)`;
  }
  /** One sentence at a time, like the subtitles of a film. `now`: it is about something that is going by, and whoever rides fast must not read about the thing before it. */
  say(text: string, hold = 0, now = false) {
    if (now) {
      this.queue.length = 0;
      if (this.left > 0) this.left = Math.min(this.left, 0.02);
    }
    this.queue.push({ text, hold: hold || 1.6 + text.length * 0.062 });
    this.next();
  }
  /** What was asked, for as long as its answers are open: somebody may look up from a page and wonder. */
  asked(text: string | null) {
    let p = this.title;
    if (!p) {
      if (!text) return;
      p = this.title = document.createElement("p");
      p.id = "asked";
      document.body.append(p);
    }
    if (text) {
      p.textContent = `\u201c${text}\u201d`;
      void p.offsetWidth;
    }
    p.classList.toggle("on", !!text);
  }
  private title: HTMLElement | null = null;
  hush() {
    this.queue.length = 0;
    this.left = 0;
    this.rest = 0;
    this.line.classList.remove("on");
    this.body.remove("saying");
  }
  private next() {
    if (this.left > 0 || this.rest > 0) return;
    const q = this.queue.shift();
    if (!q) return;
    this.left = q.hold;
    this.line.innerHTML = "";
    q.text.split("\n").forEach((t, i) => {
      if (i) this.line.append(document.createElement("br"));
      this.line.append(t);
    });
    this.fit();
    /* where subtitles belong, or a step higher if there is something to press: it is decided once, and a sentence never slides under the eyes of who is reading it */ this.line.classList.toggle(
      "low",
      !this.key.classList.contains("on"),
    );
    this.line.classList.add("on");
    this.body.add("saying");
  }
  /** The label is as wide as its longest line, and not as the room it could have taken before it was broken in two. */
  private fit() {
    const s = this.line.style,
      r = document.createRange();
    s.width = "";
    r.selectNodeContents(this.line);
    const q = [...r.getClientRects()];
    if (q.length) s.width = `calc(${Math.ceil(Math.max(...q.map((x) => x.right)) - Math.min(...q.map((x) => x.left))) + 1}px + 1.9em)`;
  }
  /** Sentences last in game time, so a film and a slow phone read the same. */
  update(dt: number) {
    this.t += dt;
    if (this.left > 0 && (this.left -= dt) <= 0) {
      this.line.classList.remove("on");
      this.body.remove("saying");
      this.rest = 0.42;
    } else if (this.rest > 0 && (this.rest -= dt) <= 0) this.next();
  }
  /** The way out of a scene, for whoever has no Escape key. */
  leave(out: (() => void) | null) {
    this.out.classList.toggle("on", !!out);
    this.out.tabIndex = out ? 0 : -1;
    this.out.onclick = out;
  }
  /** A point of light on the thing the words at the bottom are about: `p` as the camera gives it, -1 to 1. It goes out here and lights up there, it never slides across the picture. */
  mark(p: { x: number; y: number; z: number } | null, id = "") {
    const c = this.dot.classList,
      on = c.contains("on"),
      w = innerWidth,
      h = innerHeight,
      x = p ? (p.x * 0.5 + 0.5) * w : 0,
      y = p ? (0.5 - p.y * 0.5) * h : 0,
      edge = on ? -8 : 16,
      here = !!p && p.z < 1 && x > edge && x < w - edge && y > edge && y < h - edge;
    if (on && (!here || id !== this.marked)) {
      c.remove("on");
      this.unlit = this.t + 0.22;
    }
    if (!p || (this.t < this.unlit && id !== this.marked) || !here) return;
    if (this.t >= this.unlit) {
      this.marked = id;
      c.add("on");
    }
    this.dot.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
  }
  /** What the next touch or key does, if anything. `told`: it is done on the picture, not on these words. `yes`: somebody has said yes, and he is on his way there. */
  hint(key: string | null, text = "", told: boolean | "yes" = false) {
    const on = key !== null,
      id = `${key}|${text}`,
      c = this.key.classList;
    c.toggle("told", !!told);
    if (on) c.toggle("beside", / GitHub$/.test(text));
    c.toggle("yes", told === "yes");
    if (this.key.dataset.id === id) return;
    this.key.dataset.id = id;
    this.key.classList.toggle("on", on);
    if (on) this.line.classList.remove("low");
    this.key.tabIndex = on ? 0 : -1;
    if (on) this.key.innerHTML = `${key ? `<kbd>${key}</kbd>` : ""}<span></span>`;
    if (on) this.key.querySelector("span")!.textContent = text;
  }
  /** How close he is to saying yes by himself, 0 to 1: the words fill up. */
  soon(k: number) {
    const v = Math.round(k * 100) / 100;
    if (v === this.filled) return;
    this.filled = v;
    this.key.classList.toggle("soon", v > 0);
    this.key.style.setProperty("--k", `${v * 100}%`);
  }
  private filled = 0;
  /** There is something worth hearing, and the sound may be off: the button lights up. */
  listen(on: boolean) {
    this.noise.classList.toggle("listen", on);
  }
  /** The last frame: the contacts, large. */
  end(on: boolean) {
    if (!on) this.hush();
    this.over = on;
    this.body.toggle("ending", on);
  }
  /** How far the engine is, 0 to 1. */
  progress(k: number) {
    $("#wait b").style.setProperty("--k", k.toFixed(3));
  }
  /** A real frame of a place while the place itself gets ready, or null when it is there. Nobody ever looks at a black page. */
  still(place: string | null, words = "") {
    const s = $("#still"),
      w = $("#wait");
    s.classList.toggle("on", !!place);
    w.classList.toggle("on", !!place);
    this.body.toggle("waiting", !!place);
    if (!place) return;
    if (words) w.firstElementChild!.textContent = words;
    const img = s.querySelector("img")!,
      to = pack.url(`stills/${place}.webp`);
    if (img.getAttribute("src") !== to) {
      s.querySelector("source")!.srcset = pack.url(`stills/${place}-tall.webp`);
      img.src = to;
    }
  }
  veil(on: boolean, s = 0.42) {
    this.dark.style.transitionDuration = `${s}s`;
    this.dark.classList.toggle("on", on);
  }
}
