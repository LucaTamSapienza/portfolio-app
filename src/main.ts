import { WebGPURenderer } from "three/webgpu";

const canvas = document.querySelector<HTMLCanvasElement>("#game")!;
const renderer = new WebGPURenderer({ canvas, antialias: true });
renderer.setSize(innerWidth, innerHeight);
