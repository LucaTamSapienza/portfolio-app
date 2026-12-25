// How a place gets its looks: the finished level when it is on disk, grey boxes for whatever is still missing.
import type { Game } from "../game.ts";
import { greybox } from "./greybox.ts";
import { hang } from "../play/mural.ts";
import { kerbside } from "./kerbside.ts";
import { loadLevel } from "./level.ts";
import type { Place } from "./place.ts";

export async function dress(g: Game, p: Place) {
  const skip = new Set(["home"]), grey = new URLSearchParams(location.search).has("grey");
  if (!grey && (await g.assets.has(`levels/${p.name}/level.json`))) {
    const l = await loadLevel(p.name, { ktx2: g.assets.ktx2, kit: g.kit, light: g.stage.tier.lod === 1 }); l.covers.forEach((c) => skip.add(c)); p.level = l; p.root.add(l.root); await hang(g, p);
  }
  if (!grey) { const k = await kerbside(p, g.assets); if (k) { k.kinds.forEach((n) => skip.add(n)); p.root.add(k.root); p.watch.push((x, z) => k.update(x, z)); } }
  p.root.add(greybox(p.plan, p.ground, skip, g.contact.node));
}
