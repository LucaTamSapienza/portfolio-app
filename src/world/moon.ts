// A full moon, half again as wide as it really is: as wide as everybody remembers it. Wider than that, it was a lamp. It hangs where the outer wall of the Colosseum is broken, and the
// puddles have it too. Its seas are the real ones, roughly, and hardly there: a film that sees lit stone at night burns the moon almost white. With its face drawn on it, it was a medal.
import { Color, DataTexture, LinearFilter, Mesh, PlaneGeometry, RGBAFormat, SRGBColorSpace, Vector3, type Camera } from "three/webgpu";
import { uniform } from "three/tsl";
import { arrange, clear } from "../core/matter.ts";
import { noise2, smooth } from "../core/math.ts";
import { DRY, MIRRORED } from "./sun.ts";

/** While a full moon is up the small stars are gone, and next to it there are none: how much of that is true (0 to 1), and where it hangs. Read by whoever draws the stars. */
export const moonrise = { up: uniform(0), at: uniform(new Vector3(0, 0, -1)) };

/** Side of the picture in diameters: there is room for the glow of the damp air. */
const ROOM = 9,
  FAR = 420,
  SIZE = Math.tan((0.84 * Math.PI) / 180) * FAR;
const SEAS = [
  [-0.42, 0.3, 0.36],
  [0.2, 0.42, 0.24],
  [0.42, 0.14, 0.22],
  [-0.55, -0.1, 0.34],
  [-0.2, -0.42, 0.2],
  [0.62, -0.08, 0.14],
];

function picture() {
  const n = 400,
    px = new Uint8Array(n * n * 4);
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const x = ((i + 0.5) / n - 0.5) * 2 * ROOM,
        y = ((j + 0.5) / n - 0.5) * 2 * ROOM,
        d = Math.hypot(x, y),
        o = (j * n + i) * 4;
      const near = d < 1.1;
      let sea = 0;
      if (near)
        for (const [a, b, r] of SEAS)
          sea = Math.max(sea, smooth(r * 1.35, r * 0.4, Math.hypot(x - a, y - b) + (noise2(x * 5 + 3, y * 5 + 8) - 0.5) * 0.3));
      const face = !near
          ? 0
          : 0.98 -
            sea * 0.13 +
            (noise2(x * 11, y * 11 + 4) - 0.5) *
              0.04 /* flat to the very edge, as a ball of dust is when the light comes from behind one's back */,
        disc = smooth(1.08, 0.9, d),
        air = (0.2 / (0.45 + d * d) + 0.03 / (1 + d * 0.5)) * Math.max(0, 1 - d / ROOM) ** 2;
      px[o] = px[o + 1] = px[o + 2] = 255 * Math.min(1, disc ? face : 0.9);
      px[o + 3] = Math.min(255, 255 * (disc + (1 - disc) * air) + Math.random()); // rounded at random: in steps the glow would be a ring
    }
  const t = new DataTexture(px, n, n, RGBAFormat);
  t.colorSpace = SRGBColorSpace;
  t.minFilter = t.magFilter = LinearFilter;
  t.needsUpdate = true;
  return t;
}

/** `bearing` is measured from -z towards +x, both in degrees. Call `follow` with the camera at every frame. */
export function moon(bearing: number, height: number, power = 1) {
  const a = (bearing * Math.PI) / 180,
    h = (height * Math.PI) / 180,
    dir = new Vector3(Math.sin(a) * Math.cos(h), Math.sin(h), -Math.cos(a) * Math.cos(h)),
    map = picture();
  const mesh = new Mesh(
    arrange(new PlaneGeometry(SIZE * ROOM, SIZE * ROOM)),
    clear(
      {
        map,
        lit: 0,
        specular: 0,
        /* by its own picture: a glow of one colour would have no seas */ shine: power,
        color: new Color(1, 0.86, 0.66),
      },
      "moon",
    ),
  );
  mesh.name = "moon";
  mesh.frustumCulled = false;
  mesh.castShadow = false;
  mesh.renderOrder = -1;
  mesh.userData.unseen = true;
  mesh.layers.enable(DRY);
  mesh.layers.enable(MIRRORED);
  moonrise.up.value = 1;
  moonrise.at.value.copy(dir);
  return {
    mesh,
    /** Flat against the film, or a wide lens would pull it into an egg near the edge of the picture. */ follow: (eye: Camera) => {
      mesh.position.copy(eye.position).addScaledVector(dir, FAR);
      mesh.quaternion.copy(eye.quaternion);
    },
    dispose: () => {
      moonrise.up.value = 0;
      map.dispose();
      mesh.geometry.dispose();
    },
  };
}
