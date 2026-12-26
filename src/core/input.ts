// One small state for keyboard, mouse, touch and gamepad. The game never asks where an intention comes from.
import { clamp, lerp, smooth } from "./math.ts";

/** Under this share of the screen a finger rides, above it looks around. */
const BARS = 0.34;
/** Milliseconds and pixels that tell holding from tapping, pixels of slack around the middle of the bars. */
const HOLD = 170,
  SLIDE = 12,
  SLACK = 7;
/** A finger that rides. `x0`, `y0`: where the bars are straight. They follow whoever goes too far, so there is no edge to fall off. */
interface Thumb {
  id: number;
  x0: number;
  y0: number;
  x: number;
  y: number;
  t: number;
  far: number;
  on: boolean;
}

export class Input {
  throttle = 0;
  steer = 0;
  brake = false;
  /** Camera drag since the last frame, in radians. */
  lookX = 0;
  lookY = 0;
  zoom = 0;
  touch = matchMedia("(pointer: coarse)").matches;
  /** True once the visitor has asked for something: sound may start. */
  awake = false;
  pointer = { x: 0, y: 0, nx: 0, ny: 0, down: false, moved: 0 };
  enabled = true;
  /** Seconds since the last sign of life. Whoever only watches gets the whole day anyway, like a film. */
  quiet = 0;
  /** Somebody is reading: keys scroll the page and nothing else. */
  deaf = false;
  private keys = new Set<string>();
  private listeners = new Map<string, Set<(e?: any) => void>>();
  private drag: { id: number; x: number; y: number; t: number; far: number } | null = null;
  private pad: Record<string, boolean> = {};
  /** The finger on the bars, if there is one. */
  thumb: Thumb | null = null;
  /** The bars are held by a finger: what it asks for is added to what the road asks for. */
  soft = false;
  /** Something can be ridden now: scenes want fingers for themselves. */
  hands = true;

  constructor(el: HTMLElement) {
    // a mouse that stands still is told to move whenever the page under it changes: that is not a sign of life
    const alive = () => {
      this.quiet = 0;
    };
    let mx = 0,
      my = 0;
    for (const n of ["keydown", "pointerdown", "wheel", "input"]) addEventListener(n, alive, { capture: true, passive: true });
    addEventListener(
      "pointermove",
      (e) => {
        if (Math.hypot(e.clientX - mx, e.clientY - my) > 2) {
          mx = e.clientX;
          my = e.clientY;
          alive();
        }
      },
      true,
    );
    addEventListener("keydown", (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const at = e.target as HTMLElement | null;
      if (this.deaf || at?.closest?.("input,textarea,select,[contenteditable]")) return;
      if (/^(Enter|Space)$/.test(e.code) && at?.closest?.("a,button")) return; // the page's own buttons answer for themselves
      if (/^(Arrow|Space)/.test(e.code)) e.preventDefault();
      if (e.repeat) return;
      this.touch = false;
      this.keys.add(e.code);
      this.wake();
      this.emit("key", e.code);
      if (e.code === "KeyE" || e.code === "Enter") this.emit("act");
      if (e.code === "KeyF") this.emit("foot");
      if (e.code === "KeyC") this.emit("colosseum");
      if (e.code === "KeyR") this.emit("reset");
      if (e.code === "KeyH") this.emit("horn");
      if (e.code === "Escape") this.emit("back");
    });
    addEventListener("keyup", (e) => this.keys.delete(e.code));
    // a button pressed with the mouse gives the keyboard back to the scooter, or the next brake would press it again
    addEventListener("click", (e) => {
      if (e.detail > 0 && !this.deaf) (e.target as HTMLElement | null)?.closest?.<HTMLElement>("a,button")?.blur();
    });
    addEventListener("blur", () => {
      this.keys.clear();
      this.drag = this.thumb = null;
      this.pointer.down = false;
    });
    el.addEventListener("pointerdown", (e) => {
      this.touch = e.pointerType === "touch";
      this.wake();
      this.track(e);
      this.pointer.down = true;
      this.pointer.moved = 0;
      const at = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now(), far: 0 };
      if (this.touch && this.hands && !this.thumb && e.clientY > innerHeight * BARS) this.thumb = { ...at, x0: at.x, y0: at.y, on: false };
      else this.drag = at;
      try {
        el.setPointerCapture(e.pointerId);
      } catch {
        /* synthetic events have no capture */
      }
      this.emit("down", e);
    });
    el.addEventListener("pointermove", (e) => {
      this.track(e);
      const f = this.thumb;
      if (f?.id === e.pointerId) {
        f.far += Math.hypot(e.clientX - f.x, e.clientY - f.y);
        f.x = e.clientX;
        f.y = e.clientY;
        this.pointer.moved = f.far;
        return;
      }
      const d = this.drag;
      if (!d || d.id !== e.pointerId) return;
      const dx = e.clientX - d.x,
        dy = e.clientY - d.y;
      d.far += Math.hypot(dx, dy);
      d.x = e.clientX;
      d.y = e.clientY;
      this.pointer.moved = d.far;
      const k = (this.touch ? 4.2 : 3.4) / Math.max(420, Math.min(innerWidth, 1400));
      this.lookX += dx * k;
      this.lookY += dy * k;
    });
    const up = (e: PointerEvent) => {
      const f = this.thumb,
        d = f?.id === e.pointerId ? f : this.drag;
      if (!d || d.id !== e.pointerId) return;
      if (d === f) this.thumb = null;
      else this.drag = null;
      this.pointer.down = !!(this.thumb || this.drag);
      this.emit("up", e);
      if (e.type === "pointerup" && !(d === f && f.on) && d.far < 10 && performance.now() - d.t < 350) this.emit("tap", e);
    };
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
    el.addEventListener(
      "wheel",
      (e) => {
        this.zoom += clamp(e.deltaY, -80, 80) * 0.004;
      },
      { passive: true },
    );
    el.addEventListener("contextmenu", (e) => e.preventDefault());
    // Safari zooms with two fingers whatever the page says, and asks here first
    addEventListener("gesturestart", (e) => {
      if (!this.deaf) e.preventDefault();
    });
  }
  private track(e: PointerEvent) {
    const p = this.pointer;
    p.x = e.clientX;
    p.y = e.clientY;
    p.nx = (e.clientX / innerWidth) * 2 - 1;
    p.ny = 1 - (e.clientY / innerHeight) * 2;
  }
  /** Something on the page was pressed, not the picture. */
  awaken() {
    this.wake();
  }
  private wake() {
    if (!this.awake) {
      this.awake = true;
      this.emit("awake");
    }
  }
  on(name: string, fn: (e?: any) => void) {
    let l = this.listeners.get(name);
    if (!l) this.listeners.set(name, (l = new Set()));
    l.add(fn);
    return () => l!.delete(fn);
  }
  emit(name: string, e?: unknown) {
    this.listeners.get(name)?.forEach((f) => f(e));
  }
  get dragging() {
    return !!this.drag;
  }
  held(...codes: string[]) {
    return codes.some((c) => this.keys.has(c));
  }
  /** Held by the test driver as if they were keys. */
  hold(code: string, on: boolean) {
    if (on) {
      this.keys.add(code);
      this.wake();
    } else this.keys.delete(code);
  }

  update() {
    if (this.keys.size || this.pointer.down) this.quiet = 0;
    const k = (...c: string[]) => (c.some((x) => this.keys.has(x)) ? 1 : 0);
    let t = k("ArrowUp", "KeyW") - k("ArrowDown", "KeyS"),
      s = k("ArrowLeft", "KeyA") - k("ArrowRight", "KeyD"),
      b = !!k("Space");
    const pad = navigator.getGamepads?.().find((g) => g?.connected);
    if (pad) {
      const dz = (v: number) => (Math.abs(v) < 0.12 ? 0 : v),
        B = (i: number) => pad.buttons[i]?.value ?? 0;
      const gt = B(7) - B(6),
        gs = -dz(pad.axes[0] ?? 0);
      if (gt || gs || B(0)) {
        this.wake();
        this.quiet = 0;
      }
      t = clamp(t + gt, -1, 1);
      s = clamp(s + gs, -1, 1);
      b ||= B(1) > 0.5;
      this.lookX -= dz(pad.axes[2] ?? 0) * 0.045;
      this.lookY += dz(pad.axes[3] ?? 0) * 0.03;
      for (const [i, n] of [
        [0, "act"],
        [3, "foot"],
        [2, "horn"],
      ] as const) {
        const on = B(i) > 0.5;
        if (on && !this.pad[n]) this.emit(n);
        this.pad[n] = on;
      }
    }
    this.soft = false;
    const f = this.thumb;
    if (f) [t, s] = this.grip(f, t, s);
    if (!this.enabled) t = s = 0;
    this.throttle = t;
    this.steer = s;
    this.brake = this.enabled && b;
  }
  /** One finger is the whole scooter: held it goes, to the side it turns, pulled down it brakes. */
  private grip(f: Thumb, t: number, s: number): [number, number] {
    if (!this.hands) {
      f.on = false;
      return [t, s];
    }
    if (!f.on) {
      if (performance.now() - f.t < HOLD && f.far < SLIDE) return [t, s];
      f.on = true;
      f.x0 = f.x;
      f.y0 = f.y;
      this.emit("grip");
    }
    const R = this.reach;
    f.x0 = clamp(f.x0, f.x - R, f.x + R);
    f.y0 = Math.min(f.y0, f.y + 18);
    this.soft = true;
    const dx = f.x - f.x0,
      k = clamp((Math.abs(dx) - SLACK) / (R - SLACK), 0, 1);
    return [lerp(1, -1, smooth(44, 104, f.y - f.y0)), -Math.sign(dx) * k ** 1.25];
  }
  /** Pixels from straight to all the way: what a thumb can do without moving the hand. */
  get reach() {
    return clamp(Math.min(innerWidth, innerHeight) * 0.21, 62, 104);
  }
  /** Reads and clears the drag. */
  look() {
    const r = [this.lookX, this.lookY, this.zoom] as const;
    this.lookX = this.lookY = this.zoom = 0;
    return r;
  }
}
