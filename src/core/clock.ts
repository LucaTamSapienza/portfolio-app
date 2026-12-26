// Game time for little scenes: `await clock.wait(1)` stops when the game stops.
export class Clock {
  t = 0;
  private jobs = new Set<{ step: (dt: number) => boolean; done: () => void }>();
  update(dt: number) {
    this.t += dt;
    for (const j of [...this.jobs])
      if (j.step(dt)) {
        this.jobs.delete(j);
        j.done();
      }
  }
  private job(step: (dt: number) => boolean) {
    return new Promise<void>((done) => this.jobs.add({ step, done }));
  }
  wait(s: number) {
    return this.job((dt) => (s -= dt) <= 0);
  }
  until(f: () => boolean, atMost = Infinity) {
    return this.job((dt) => f() || (atMost -= dt) <= 0);
  }
  /** Runs `f` at every step until it says that it is over. */
  run(f: (dt: number) => boolean) {
    return this.job(f);
  }
  /** Waits for what takes its own time: a file, a shader. If the ride goes somewhere else meanwhile, what comes after this line never happens. */
  of(p: Promise<unknown>) {
    let over = false;
    const end = () => {
      over = true;
    };
    p.then(end, end);
    return this.until(() => over);
  }
  /** Runs `f` with an eased 0 to 1 for `s` seconds. */
  tween(s: number, f: (k: number, raw: number) => void) {
    let t = 0;
    return this.job((dt) => {
      t = Math.min(1, t + dt / Math.max(s, 1e-3));
      f(t * t * (3 - 2 * t), t);
      return t >= 1;
    });
  }
  clear() {
    this.jobs.clear();
  }
}
