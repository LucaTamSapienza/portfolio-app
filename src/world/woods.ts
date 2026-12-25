// Which model stands for which tree, and which of its three versions is drawn at a distance. Plain numbers, so tests can ask too.
import { smooth } from "../core/math.ts";

/** Types of the plans and the models that stand for them. `tall`: small plants lose their detail sooner. */
export const KINDS: Record<string, { models: string[]; tall: number }> = {
  pine: { models: ["pine_a", "pine_b", "pine_c"], tall: 14 }, cypress: { models: ["cypress_a", "cypress_b"], tall: 12 }, tree_plane: { models: ["tree_plane_a", "tree_plane_b"], tall: 11 },
  lemon: { models: ["lemon_a"], tall: 4 }, oleander: { models: ["oleander_a", "oleander_b"], tall: 4 }, pine_far: { models: ["pine_far_a", "pine_far_b"], tall: 14 },
};
export const modelOf = (type: string, seed: number) => { const m = KINDS[type].models; return m[(seed + Math.floor(seed / m.length)) % m.length]; };
/** Metres at which the second and the third version take over, for a tree of fourteen metres, and half the stretch they need. Where frames are not added up (`light`) two
 *  versions that share the pixels are a crown full of dots: there the change takes two strides. */
const TO1 = 25, TO2 = 70, BLEND = 3, BLEND2 = 7, STRIDES = 0.22;
/** How much of each version is drawn, null for nothing. The one that arrives (positive) keeps the pixels whose noise is below its
 *  number, the one that leaves (negative) all the others: together they are always one whole tree. `fresh`: the first version has
 *  only just arrived, from 0 to 1, and takes its place little by little. */
export function share(d: number, light: boolean, far = false, fresh = 1): (number | null)[] {
  const k = light ? 0.6 : 1, a = light || far ? 1 : Math.max(1 - fresh, smooth(TO1 - BLEND, TO1 + BLEND, d)), w = BLEND2 * k * (light ? STRIDES : 1), b = smooth(TO2 * k - w, TO2 * k + w, d);
  return [a < 1 ? (a > 0 ? -a : 1) : null, a > 0 && b < 1 ? (b > 0 ? -b : a) : null, b > 0 ? b : null];
}
