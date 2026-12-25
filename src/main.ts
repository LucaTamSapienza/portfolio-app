import { Game } from "./game.ts";
import { arches } from "./play/arches.ts";
import { home } from "./play/home.ts";
import { minerva } from "./play/minerva.ts";
import { office } from "./play/office.ts";
import { panda, tweet } from "./play/parked.ts";
import { piano } from "./play/piano.ts";
import { mural } from "./play/mural.ts";
import { storm } from "./play/papers.ts";
import type { PlaceName } from "./world/place.ts";

const q = new URLSearchParams(location.search), game = new Game(document.querySelector<HTMLCanvasElement>("#game")!);
game.plays = { borgata: [home, piano, tweet], sanlorenzo: [mural, storm, panda], martes: [office], minerva: [minerva], colosseo: [arches] };
(window as any).roma = game;
document.querySelector("#to-colosseum")!.addEventListener("click", () => void game.jump("colosseo"));
game.start((q.get("at") as PlaceName) ?? "borgata").catch((e) => {
  // no graphics card, or one that gave up: the picture of the street stays, and the words take over
  console.error(e); document.body.classList.add("no-3d"); const t = document.querySelector<HTMLElement>("#text")!; if (t.textContent!.trim()) t.hidden = false; else game.hud.say("Your browser cannot draw Rome. My contacts are right here.", 1e6);
});

const sound = document.querySelector<HTMLButtonElement>("#to-sound")!;
sound.addEventListener("click", () => { const off = sound.getAttribute("aria-pressed") === "true"; sound.setAttribute("aria-pressed", String(!off)); void game.sound.start(); game.sound.mute(off); });
