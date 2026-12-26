// What leaves the scene leaves the graphics card too. A day goes round and round, and somebody forgotten on every lap ends up filling a phone.
import type { Object3D } from "three/webgpu";

/** Gives back what only this thing wore: shapes, bones, the pictures drawn by hand for it. What belongs to everybody is marked `shared` and stays. */
export function free(root: Object3D) {
  root.traverse((o: any) => {
    if (!o.isMesh) return;
    o.skeleton?.dispose();
    if (o.userData.shared) return;
    o.geometry?.dispose();
    for (const m of [o.material].flat()) {
      if (!m || m.userData?.shared) continue;
      // soft stains, splashes, words: drawn for this one. The plain colours that stand for a missing picture are one pixel wide, and everybody's
      for (const v of Object.values(m.userData?.look ?? {}) as any[])
        if (v?.isTexture && (v.isDataTexture || v.isCanvasTexture) && v.image?.width > 1 && !v.userData.shared) v.dispose();
      for (const v of Object.values(m) as any[]) if (v?.isTexture && !v.userData?.shared) v.dispose();
      m.dispose();
    }
  });
}
