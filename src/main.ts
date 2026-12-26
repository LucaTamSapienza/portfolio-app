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
import { sleepers } from "./play/sleepers.ts";
import { storm } from "./play/papers.ts";
import { threshold } from "./play/threshold.ts";
import { folk } from "./play/folk.ts";
import { traffic } from "./play/traffic.ts";
import { neighbours } from "./play/volsci.ts";
import { reading } from "./ui/reading.ts";
import type { PlaceName } from "./world/place.ts";

const q = new URLSearchParams(location.search),
  game = new Game(document.querySelector<HTMLCanvasElement>("#game")!);
game.plays = {
  borgata: [home, piano, tweet, traffic, folk, ginger, pigeons, sleepers, cold, threshold],
  sanlorenzo: [mural, storm, panda, ginger, pigeons, neighbours, folk, threshold],
  martes: [office, traffic, folk, ginger, pigeons, threshold],
  minerva: [minerva, folk, ginger, cold, threshold],
  colosseo: [arches, folk, ginger, gulls, cold, threshold],
};
(window as any).roma = game;
const page = reading(game);
document.querySelector("#to-colosseum")!.addEventListener("click", game.toWork);
game.onList = () => page.open(".night");
void page.closed
  .then(() => game.start((q.get("at") as PlaceName) ?? "borgata"))
  .catch((e) => {
    console.error(e);
    page.instead();
  });

// what counts is what can be heard: before the first touch the browser keeps everything quiet
document.querySelector("#to-sound")!.addEventListener("click", () => {
  const off = game.sound.live;
  game.sound.mute(off);
  if (!off) void game.sound.start();
});
