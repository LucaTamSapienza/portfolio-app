import { Game } from "./game.ts";
import { arches } from "./play/arches.ts";
import { cold } from "./play/cold.ts";
import { ginger } from "./play/ginger.ts";
import { home } from "./play/home.ts";
import { minerva } from "./play/minerva.ts";
import { office } from "./play/office.ts";
import { panda, tweet } from "./play/parked.ts";
import { piano } from "./play/piano.ts";
import { mural } from "./play/mural.ts";
import { gulls, pigeons } from "./play/pigeons.ts";
import { storm } from "./play/papers.ts";
import { traffic } from "./play/traffic.ts";
import { reading } from "./ui/reading.ts";
import type { PlaceName } from "./world/place.ts";

const q = new URLSearchParams(location.search), game = new Game(document.querySelector<HTMLCanvasElement>("#game")!);
game.plays = { borgata: [home, piano, tweet, traffic, ginger, pigeons, cold], sanlorenzo: [mural, storm, panda, ginger, pigeons], martes: [office, traffic, ginger, pigeons], minerva: [minerva, ginger, cold], colosseo: [arches, ginger, gulls, cold] };
(window as any).roma = game;
const page = reading(game);
document.querySelector("#to-colosseum")!.addEventListener("click", () => void game.jump("colosseo"));
void page.closed.then(() => game.start((q.get("at") as PlaceName) ?? "borgata")).catch((e) => { console.error(e); page.instead(); });

const sound = document.querySelector<HTMLButtonElement>("#to-sound")!;
sound.addEventListener("click", () => { const off = sound.getAttribute("aria-pressed") === "true"; sound.setAttribute("aria-pressed", String(!off)); void game.sound.start(); game.sound.mute(off); });
