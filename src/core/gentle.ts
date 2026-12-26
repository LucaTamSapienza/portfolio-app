/** Somebody has asked every page for less movement: no blur, no shaking of the hand that holds the camera, no takes of a film. The ride stays. */
export const gentle = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
