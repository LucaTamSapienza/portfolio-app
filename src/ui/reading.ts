// The text version opens over the ride with #text. Opening it needs no script: this only stops the game behind it and hands the keyboard over.
import type { Game } from "../game.ts";

export function reading(game: Game) {
  const page = document.querySelector<HTMLElement>("#text")!,
    from = document.querySelector<HTMLElement>("#to-text")!;
  let was = false,
    start = () => {};
  /** Whoever comes straight to the words does not pay for the city. */
  const closed = new Promise<void>((r) => (start = r));
  const turn = () => {
    const on = location.hash === "#text" || document.body.classList.contains("no-3d");
    if (!on) start();
    if (on === was) return;
    was = on;
    game.rest(on);
    (on ? page : from).focus({ preventScroll: true });
  };
  addEventListener("hashchange", turn);
  addEventListener("keydown", (e) => {
    if (e.key === "Escape" && location.hash === "#text") location.hash = "";
  });
  turn();
  /** No 3D here: the words are the site. */
  return {
    closed,
    /** Opens the words at one point of them, for whoever asked for that. */
    open(at: string) {
      location.hash = "#text";
      requestAnimationFrame(() => page.querySelector(at)?.scrollIntoView({ block: "start" }));
    },
    instead() {
      document.body.classList.add("no-3d");
      turn();
    },
  };
}
