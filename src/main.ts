import { Game } from "./game.ts";
import type { PlaceName } from "./world/place.ts";

const q = new URLSearchParams(location.search), game = new Game(document.querySelector<HTMLCanvasElement>("#game")!);
(window as any).roma = game;
document.querySelector("#to-colosseum")!.addEventListener("click", () => void game.jump("colosseo"));
game.start((q.get("at") as PlaceName) ?? "borgata").catch((e) => { console.error(e); document.body.classList.add("no-3d"); });
