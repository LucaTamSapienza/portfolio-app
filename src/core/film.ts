// The film in the camera: AgX, with the two dials a colourist turns first. AgX alone is flat by design; a clear afternoon
// wants dark shadows and full colours, a night wants to be left alone.
import * as TSL from "three/tsl";

const { clamp, dot, log2, mat3, max, pow, vec3 } = TSL as any;
type N = any;
const IN = mat3(vec3(0.6274, 0.0691, 0.0164), vec3(0.3293, 0.9195, 0.088), vec3(0.0433, 0.0113, 0.8956)), OUT = mat3(vec3(1.6605, -0.1246, -0.0182), vec3(-0.5876, 1.1329, -0.1006), vec3(-0.0728, -0.0083, 1.1187));
const INSET = mat3(vec3(0.856627153315983, 0.137318972929847, 0.11189821299995), vec3(0.0951212405381588, 0.761241990602591, 0.0767994186031903), vec3(0.0482516061458583, 0.101439036467562, 0.811302368396859));
const OUTSET = mat3(vec3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826), vec3(-0.11060664309660323, 1.157823702216272, -0.11060664309660294), vec3(-0.016493938717834573, -0.016493938717834257, 1.2519364065950405));

/** Light in, linear colour of the screen out. `contrast` and `colour` are 1 for plain AgX. */
export function film(light: N, contrast: N, colour: N): N {
  const x = clamp(log2(max(INSET.mul(IN.mul(light)), 1e-10)).add(12.47393).div(16.5), 0, 1).toVar(), x2 = x.mul(x).toVar(), x4 = x2.mul(x2).toVar();
  const curve = x4.mul(x2).mul(15.5).sub(x4.mul(x).mul(40.14)).add(x4.mul(31.96)).sub(x2.mul(x).mul(6.868)).add(x2.mul(0.4298)).add(x.mul(0.1191)).sub(0.00232);
  const bent = pow(max(curve, 0), vec3(contrast)).toVar(), grey = dot(bent, vec3(0.2126, 0.7152, 0.0722)), full = bent.sub(grey).mul(colour).add(grey);
  return clamp(OUT.mul(pow(max(OUTSET.mul(full), 0), vec3(2.2))), 0, 1);
}
