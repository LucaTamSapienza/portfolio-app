// How coarse the picture is. Whatever is thinner than a pixel has to know, or it turns into dots.
import { Vector3 } from "three/webgpu";
import * as TSL from "three/tsl";

/** Metres that one pixel of the picture being drawn covers, one metre away from the lens. */
export const grain = (TSL as any).uniform(0.001);
export const setGrain = (fov: number, lines: number) => { grain.value = (2 * Math.tan((fov * Math.PI) / 360)) / Math.max(1, lines); };

/** How far the camera travels, in metres, while its shutter is open: whatever knows how to draw itself moving does it by itself. */
export const carry = (TSL as any).uniform(new Vector3());

let adds = false;
/** Whether frames are added up over time on this machine. */
export const addUp = (yes: boolean) => { adds = yes; };
/** Whether every frame stands alone, as on a phone. There the edge of a leaf is smoothed by the four samples of its pixel, like the edge of a wall: see `edged`. */
export const alone = () => !adds;
/** The alpha of a cut-out for a material with `alphaToCoverage`: the engine starts its ramp at the threshold, and half a pixel earlier nothing gets thinner. */
export const edged = (a: any) => (alone() ? a.add((TSL as any).fwidth(a).mul(0.5)) : a);
/** One throw of the dice for the whole frame, from 0 to 1, where frames add up. Always 0 where each stands alone. */
export const throwOf = (TSL as any).uniform(0).onFrameUpdate((f: { frameId: number }) => (adds ? (f.frameId * 0.6180339887) % 1 : 0));
/** The same for dice that are different in every pixel. Those never advance by equal steps: whatever slid across the picture at that very pace got the same number
 *  frame after frame, and its grain stood still on it like the teeth of a comb. The squares of the frames keep time with nothing. */
const chance = (by: number) => (TSL as any).uniform(0).onFrameUpdate((f: { frameId: number }) => (adds ? ((f.frameId % 8192) ** 2 * by) % 1 : 0));
export const luck = chance(0.6180339887), fate = chance(0.7548776662);
/** For dice that turn something round: sixteen frames go once round the whole circle, each as far as it can from those before it. Whatever stands still is added up without
 *  a trace of them, and what slides by never finds the same number twice in a row, as it would with equal steps. Times five, because the lens trembles in this same order: without it one side of every pixel only ever saw one side of the disc. */
export const wheel = (TSL as any).uniform(0).onFrameUpdate((f: { frameId: number }) => { if (!adds) return 0; let k = f.frameId % 16, r = 0; for (let i = 0; i < 4; i++) { r = r * 2 + (k & 1); k >>= 1; } return ((r * 5) % 16) / 16; });
