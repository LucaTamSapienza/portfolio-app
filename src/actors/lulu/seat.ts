// What a sitting cat keeps for herself: the dark under four paws, two thighs and a tail (../touch.ts), measured on her own body in the pose.
import type { Object3D, SkinnedMesh } from "three/webgpu";
import { touch } from "../touch.ts";

/** `body` is sitting while this is called, `cat` is what carries her size. `sunk`: how deep in her own hair she sits, in metres of the cat as she was modelled. */
export const seat = (body: SkinnedMesh, cat: Object3D, sunk = 0) => touch([body], cat, { mid: [0, 0.02], half: [0.2, 0.2], floor: sunk, cell: 0.005, near: [0.0075, 0.013], wide: [0.021, 0.045], dark: [0.8, 0.34] });
