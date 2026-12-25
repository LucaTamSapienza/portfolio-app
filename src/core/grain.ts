// How coarse the picture is. Whatever is thinner than a pixel has to know, or it turns into dots.
import * as TSL from "three/tsl";

/** Metres that one pixel of the picture being drawn covers, one metre away from the lens. */
export const grain = (TSL as any).uniform(0.001);
export const setGrain = (fov: number, lines: number) => { grain.value = (2 * Math.tan((fov * Math.PI) / 360)) / Math.max(1, lines); };

let adds = false;
/** Whether frames are added up over time on this machine. */
export const addUp = (yes: boolean) => { adds = yes; };
/** One throw of the dice for the whole frame, from 0 to 1, where frames add up. Always 0 where each stands alone. */
export const throwOf = (TSL as any).uniform(0).onFrameUpdate((f: { frameId: number }) => (adds ? (f.frameId * 0.6180339887) % 1 : 0));
