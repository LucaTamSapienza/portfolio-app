// Few shaders for many things. A family is one graph of nodes: what changes from one material to the next (a colour, a
// texture, a switch) is read from `material.userData.look` at the moment it is drawn, so all of them share one program.
// Every new program costs a first-time visitor on Safari a third of a second of standing still; every new look, nothing.
import {
  CubeTexture,
  CubeTextureNode,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  RGBAFormat,
  RepeatWrapping,
  TextureNode,
  type Material,
  type Object3D,
  type Texture,
} from "three/webgpu";
import { uniform } from "three/tsl";

type N = any;
type Ask<T> = (look: any, object: Object3D, material: Material) => T;

/** One pixel that stands where a texture is missing. */
export function pixel(r: number, g: number, b: number, a = 255) {
  const t = new DataTexture(new Uint8Array([r, g, b, a]), 1, 1, RGBAFormat);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.needsUpdate = true;
  t.userData.shared = true;
  return t;
}
export const WHITE = pixel(255, 255, 255),
  GREY = pixel(128, 128, 128),
  FLAT = pixel(128, 128, 255),
  BLACK = pixel(0, 0, 0);

let made = 0;
/** A texture that every material fills with its own. three names a texture after what is inside when the shader is written:
 *  here the place is named, or two materials would swap theirs. */
class Slot extends TextureNode {
  slot = 0;
  customCacheKey() {
    return this.slot * 7919 + 13;
  }
  clone(): any {
    const c = super.clone() as unknown as Slot;
    c.slot = this.slot;
    return c;
  }
}
class CubeSlot extends CubeTextureNode {
  slot = 0;
  customCacheKey() {
    return this.slot * 7919 + 29;
  }
  clone(): any {
    const c = super.clone() as unknown as CubeSlot;
    c.slot = this.slot;
    return c;
  }
}
const fill = (n: any, standIn: Texture, ask: Ask<Texture | null | undefined>) => {
  n.slot = ++made;
  n.mergeable = false;
  n.onObjectUpdate(({ material, object }: any) => ask(material.userData.look ?? {}, object, material) ?? standIn);
  return n as N;
};
export const slot = (ask: Ask<Texture | null | undefined>, standIn: Texture = WHITE): N => fill(new Slot(standIn), standIn, ask);
export const cubeSlot = (ask: Ask<Texture | null | undefined>, standIn: Texture = new CubeTexture()): N =>
  fill(new CubeSlot(standIn as CubeTexture), standIn, ask);
/** A number, a colour or a vector that every material sets for itself. `start` decides the type. */
export const knob = (start: any, ask: Ask<any>): N =>
  (uniform(start) as N).onObjectUpdate(({ material, object }: any) => ask(material.userData.look ?? {}, object, material) ?? start);
