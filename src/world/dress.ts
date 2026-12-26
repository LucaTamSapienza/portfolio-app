// How a place gets its looks: the finished level when it is on disk, grey boxes for whatever is still missing.
import { Vector3, Vector4, type Camera, type Mesh } from "three/webgpu";
import { Starlings } from "../fx/starlings.ts";
import type { Game } from "../game.ts";
import { raise } from "../play/goddess.ts";
import { hang } from "../play/mural.ts";
import { furniture } from "./furniture.ts";
import { grates } from "./grates.ts";
import { greybox } from "./greybox.ts";
import { HOURS } from "./hours.ts";
import { kerbside } from "./kerbside.ts";
import { loadLevel, type Behind } from "./level.ts";
import { monument } from "./monument.ts";
import { lampOf, type Place } from "./place.ts";
import { stains, standing } from "./stains.ts";
import { Sweep } from "./sweep.ts";
import { Thrift } from "./thrift.ts";
import { loadTrees } from "./trees.ts";
import { onRoad } from "./tunnel/glow.ts";

export async function dress(g: Game, p: Place) {
  const skip = new Set(["home"]),
    grey = new URLSearchParams(location.search).has("grey"),
    tier = g.stage.tier;
  const finished = !grey && (await g.assets.has(`levels/${p.name}/level.json`)),
    woods = grey ? null : await loadTrees(g.assets, { light: tier.lod === 1, soft: tier.temporal });
  if (finished) {
    const l = await loadLevel(p.name, {
      ktx2: g.assets.ktx2,
      kit: g.kit,
      light: tier.lod === 1,
      pines: !!woods,
      shade: HOURS[p.name].shade,
      stone: HOURS[p.name].stone,
      setts: p.plan.zones.setts as number | undefined,
    });
    l.covers.forEach((c) => skip.add(c));
    p.level = l;
    l.light.gates = Object.values(p.mouths).map(({ id, portal: q }) => ({
      at: new Vector4(q.x, q.z, Math.sin(q.yaw), Math.cos(q.yaw)),
      tint: lampOf(p.name, id).multiplyScalar(onRoad() * (HOURS[p.name].tongue ?? 1)),
    }));
    l.behind = p.plan.zones.behind as Behind[] | undefined;
    p.root.add(l.root);
    if (tier.lod === 1) {
      const s = new Sweep(l.root.children as Mesh[], l.root),
        f = (c: Camera) => s.update(c);
      g.stage.before.add(f);
      p.leave.push(() => {
        g.stage.before.delete(f);
        s.dispose();
      });
    }
    if (!g.started) g.stage.ahead(l.root);
    for (const [x, z, r] of l.info.anchors.piers ?? []) p.walls.add([x, z, x, z, r]);
    await hang(g, p);
  }
  if (!grey && p.plan.colosseum && (await monument(g, p))) skip.add("colosseum");
  if (!grey) {
    const all = await Promise.all([kerbside(p, g.assets, { light: tier.lod === 1 }), furniture(p, g.assets, { light: tier.lod === 1 })]),
      under = [
        ...all.flatMap((k) => k?.under ?? []),
        ...(p.level && tier.lod !== 1 ? standing(p.level, (HOURS[p.name].damp ?? 0) > 0.3) : []),
      ];
    if (under.length) p.root.add(stains(under, (x, z) => p.ground.height(x, z)));
    for (const k of all)
      if (k) {
        k.kinds.forEach((n) => skip.add(n));
        p.root.add(k.root);
        p.watch.push((x, z) => k.update(x, z));
      }
  }
  if (finished) p.root.add(grates(p, tier.aniso));
  if (woods) {
    p.wind = woods.wind;
    const grove = woods.place(p.plan.props, p.ground, p.level?.probes ?? null, { beyond: p.level?.farPines, night: p.level?.info.night });
    (grove.userData.kinds as Set<string>).forEach((n) => skip.add(n));
    p.root.add(grove);
    p.leave.push(() => woods.leave(grove));
    p.watch.push((x, z) => woods.update(x, z, grove));
  }
  if (tier.lod === 1) {
    const t = new Thrift(p.root, g.rig.camera.position);
    p.watch.push((x, z) => t.update(x, z));
  }
  if (!grey) await raise(g, p);
  if (finished && p.name === "martes") p.root.add(new Starlings(new Vector3(92, 70, 520), Math.round(8000 * tier.crowd ** 0.5)).mesh);
  // nothing grey in a finished place: what a phone does without, or a file that never came, leaves no block behind
  if (finished) skip.add("props");
  p.root.add(greybox(p.plan, p.ground, skip, g.contact.node));
}
