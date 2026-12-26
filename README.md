# Luca Tam, on a scooter

My personal site is a small open world: Rome, one day, a scooter, and a cat in the backpack.

- **Ride:** WASD or the arrow keys. On a phone, hold to ride and slide to steer. If you touch nothing, it rides by itself.
- **Get off:** E, or tap, wherever a place offers something to do.
- **In a hurry:** there is a button that takes you straight to the Colosseum, and a text version.

## Run it

```bash
npm install
npm run dev      # http://localhost:5180
npm run build    # static site in dist/
npm run eyes     # plays the game alone in Chrome, takes pictures, measures
```

Built with Three.js (WebGPU, with WebGL 2 as a fallback), Blender and a lot of patience. How it works, and the rules it follows, are in [AGENTS.md](AGENTS.md). Models, textures and sounds made by others are listed in [CREDITS.md](CREDITS.md).
