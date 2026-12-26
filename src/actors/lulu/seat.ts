// What a sitting cat keeps for herself: the dark under four paws, two thighs and a tail (../touch.ts), measured on her own body in the pose.
import type { Object3D, SkinnedMesh } from "three/webgpu";
import { touch } from "../touch.ts";

/** `body` is sitting while this is called, `cat` is what carries her size. `sunk`: how deep in her own hair she sits, in metres of the cat as she was modelled. */
export const seat = (body: SkinnedMesh, cat: Object3D, sunk = 0) =>
  touch([body], cat, {
    mid: [0, 0.02],
    half: [0.34, 0.34],
    floor: sunk,
    cell: 0.0095,
    near: [0.021, 0.02],
    /* her hair ends three centimetres outside her skin and covers whatever is closer than that: the dark has to come out from under it */ wide: [
      0.1, 0.18,
    ],
    dark: [0.85, 0.7],
  });
