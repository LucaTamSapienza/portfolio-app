// @ts-nocheck
// Temporal upscaling. This is TAAUNode of three.js r188 (examples/jsm/tsl/display/TAAUNode.js), MIT License, Copyright 2010-2026
// three.js authors, with some changes: see "Ours" below. Look at the original for what each number means.
import {
  AdditiveBlending,
  HalfFloatType,
  Vector2,
  RenderTarget,
  RendererUtils,
  QuadMesh,
  NodeMaterial,
  Node,
  NodeUpdateType,
  Matrix4,
} from "three/webgpu";
import {
  float,
  Fn,
  texture,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
  luminance,
  convertToTexture,
  passTexture,
  velocity,
  ivec2,
  mix,
  context,
  OnBeforeRenderPipeline,
  OnAfterRenderPipeline,
  safeHalfFloat,
  output,
  positionPrevious,
  projectionDepth,
  step,
  viewZToPerspectiveDepth,
  cameraViewMatrix,
  positionLocal,
} from "three/tsl";
import { clipAABB, flickerReduction, sampleCurrentDepth } from "three/addons/tsl/utils/TAAUtils.js";
import { haltonSequence } from "three/addons/math/Halton.js";
import { Reprojection } from "three/addons/utils/Reprojection.js";

/** 1 while something throws a quick shadow in front of a camera that stands still. */
export const restless = uniform(0);

const _quadMesh = /*@__PURE__*/ new QuadMesh();
const _size = /*@__PURE__*/ new Vector2();
const _jitterMatrix = /*@__PURE__*/ new Matrix4();

let _rendererState;

/** Ours: how much light there is over the whole street, for whoever changes all of it at once. A flash of lightning made every memory wrong, so for a third of a second
 *  the street was drawn from one frame at a time, all steps and grain: the old picture is read as if it had been taken in the light of now. */
export const daylight = { now: 1 };
let _lightBefore = 1;
const flare = /*@__PURE__*/ uniform(1).onFrameUpdate(() => {
  const k = daylight.now / _lightBefore;
  _lightBefore = daylight.now;
  return Math.min(6, Math.max(0.16, k));
});

class TAAUNode extends Node {
  static get type() {
    return "TAAUNode";
  }

  constructor(beautyNode, depthNode, velocityNode, camera) {
    super("vec4");

    this.isTAAUNode = true;

    this.updateBeforeType = NodeUpdateType.FRAME;

    this.beautyNode = beautyNode;

    this.depthNode = depthNode;

    this.velocityNode = velocityNode;

    this.camera = camera;

    this.depthThreshold = 0.0005;

    this.edgeDepthDiff = 0.001;

    this.maxVelocityLength = 128;

    this.currentFrameWeight = 0.025;

    this._jitterIndex = 0;

    this._jitterOffset = uniform(new Vector2());

    this._historyRenderTarget = new RenderTarget(1, 1, { depthBuffer: false, type: HalfFloatType });
    this._historyRenderTarget.texture.name = "TAAU / History";

    this._resolveRenderTarget = new RenderTarget(1, 1, { depthBuffer: false, type: HalfFloatType });
    this._resolveRenderTarget.texture.name = "TAAU / Resolve";

    this._resolveMaterial = new NodeMaterial();
    this._resolveMaterial.name = "TAAU.resolve";

    this._seedMaterial = new NodeMaterial();
    this._seedMaterial.name = "TAAU.seed";

    this._textureNode = passTexture(this, this._resolveRenderTarget.texture);

    this._originalProjectionMatrix = new Matrix4();

    this._viewOffsetEnabled = false;

    this._cameraNearFar = uniform(new Vector2());

    this._historyTextureNode = texture(this._historyRenderTarget.texture);

    this._reprojection = new Reprojection(depthNode, velocityNode, camera);
    this._reprojection.previousDepthNode.value.name = "TAAU / Previous Depth";
  }

  getTextureNode() {
    return this._textureNode;
  }

  setSize(outputWidth, outputHeight) {
    this._historyRenderTarget.setSize(outputWidth, outputHeight);
    this._resolveRenderTarget.setSize(outputWidth, outputHeight);
  }

  setViewOffset(inputWidth, inputHeight) {
    // save original/unjittered projection matrix for velocity pass

    this._originalProjectionMatrix.copy(this.camera.projectionMatrix);
    this._viewOffsetEnabled = true;

    velocity.setProjectionMatrix(this._originalProjectionMatrix);

    // The jitter range must span one output pixel (not one input pixel),
    // so we shrink the input-pixel-unit offset by the ratio of input to
    // output resolution.

    const haltonOffset = _haltonOffsets[this._jitterIndex];
    const jitterX = haltonOffset[0] - 0.5;
    const jitterY = haltonOffset[1] - 0.5;

    this._jitterOffset.value.set(jitterX, jitterY);

    this.camera.projectionMatrix.premultiply(_jitterMatrix.makeTranslation((-2 * jitterX) / inputWidth, (2 * jitterY) / inputHeight, 0));

    this.camera.projectionMatrixInverse.copy(this.camera.projectionMatrix).invert();
  }

  clearViewOffset() {
    if (this._viewOffsetEnabled === false) return;

    this._viewOffsetEnabled = false;

    this.camera.projectionMatrix.copy(this._originalProjectionMatrix);
    this.camera.projectionMatrixInverse.copy(this._originalProjectionMatrix).invert();

    velocity.setProjectionMatrix(null);

    // update jitter index

    this._jitterIndex++;
    this._jitterIndex = this._jitterIndex % _haltonOffsets.length;
  }

  updateBefore(frame) {
    const { renderer } = frame;

    this._cameraNearFar.value.set(this.camera.near, this.camera.far);

    // the output dimensions are derived from the renderer's drawing buffer

    const drawingBufferSize = renderer.getDrawingBufferSize(_size);
    const outputWidth = drawingBufferSize.width;
    const outputHeight = drawingBufferSize.height;

    //

    _rendererState = RendererUtils.resetRendererState(renderer, _rendererState);

    //

    const needsRestart =
      this._reprojection.needsHistoryReset() ||
      this._historyRenderTarget.width !== outputWidth ||
      this._historyRenderTarget.height !== outputHeight;

    this.setSize(outputWidth, outputHeight);

    // swap history and resolve

    const historyRenderTarget = this._historyRenderTarget;
    this._historyRenderTarget = this._resolveRenderTarget;
    this._resolveRenderTarget = historyRenderTarget;

    this._historyTextureNode.value = this._historyRenderTarget.texture;
    this._textureNode.value = this._resolveRenderTarget.texture;

    // every time the dimensions change we need fresh history data

    if (needsRestart === true) {
      // Seed the history with a bilinear upscale of the current beauty
      // buffer. Without this the first frames after a resize fade in
      // from black because the history target was cleared. The seed
      // material is a quad pass that samples beauty at output UVs, so
      // it produces an output-sized image regardless of the input size.

      renderer.setRenderTarget(this._historyRenderTarget);
      _quadMesh.material = this._seedMaterial;
      _quadMesh.name = "TAAU / Seed";
      _quadMesh.render(renderer);
      renderer.setRenderTarget(null);
    }

    // resolve

    renderer.setRenderTarget(this._resolveRenderTarget);
    _quadMesh.material = this._resolveMaterial;
    _quadMesh.name = "TAAU";
    _quadMesh.render(renderer);
    renderer.setRenderTarget(null);

    // store the depth and camera matrices for the next frame

    this._reprojection.update(renderer);

    // restore

    RendererUtils.restoreRendererState(renderer, _rendererState);
  }

  setup(builder) {
    this.depthNode.build(builder);
    this.velocityNode.build(builder);
    this.beautyNode.build(builder);

    if (builder.renderPipeline && !builder.context.renderPipelineState.viewOffsetOwner) {
      builder.context.renderPipelineState.viewOffsetOwner = this;

      OnBeforeRenderPipeline(() => {
        const beautyRenderTarget = this.beautyNode.isRTTNode ? this.beautyNode.renderTarget : this.beautyNode.passNode.renderTarget;

        const inputWidth = beautyRenderTarget.texture.width;
        const inputHeight = beautyRenderTarget.texture.height;

        this.setViewOffset(inputWidth, inputHeight);
      });

      OnAfterRenderPipeline(() => {
        this.clearViewOffset();
      });
    }

    const historyNode = this._historyTextureNode;

    // --- TAAU resolve ---
    //
    // For each output pixel, we map its position into input-pixel space,
    // find the closest jittered input sample, and reconstruct the current
    // color as a weighted sum of the 3×3 neighborhood around that sample.
    // The same samples supply the moments for variance clipping and the
    // color bounds for deringing.

    const resolve = Fn(() => {
      const uvNode = uv();
      const inputSize = this.beautyNode.size(); // ivec2
      const inputSizeF = vec2(inputSize);

      // output pixel center in input-pixel coordinates

      const pIn = uvNode.mul(inputSizeF);

      // the input sample at integer texel (m, n) was rendered at world
      // position (m + 0.5 + jitter). Solving for the closest tap gives:

      const closestTapF = pIn.sub(vec2(0.5).add(this._jitterOffset)).round();
      const closestTap = ivec2(closestTapF);

      // depth dilation around the closest input tap

      const currentDepth = sampleCurrentDepth(this.depthNode, closestTapF, this._cameraNearFar);
      const closestDepth = currentDepth.get("closestDepth");
      const closestPositionTexel = currentDepth.get("closestPositionTexel");
      const farthestDepth = currentDepth.get("farthestDepth");

      // reproject using the velocity sampled at the dilated depth tap

      // Ours: the original asks where the point seen a frame ago is now, as if it had stayed where it was. Whoever rides along with the
      // camera never does: sixteen centimetres a frame, and every memory of him was thrown away, so he was all steps and crumbs while
      // the street behind him was smooth. `motion` also says how far from the eye this very point was a frame ago: that is what the
      // old picture must show there, or something else was in front.

      const motion = this.velocityNode.load(closestPositionTexel).toConst();
      const historyUV = uvNode.sub(motion.xy.mul(vec2(0.5, -0.5))).toConst();
      const isSky = closestDepth.greaterThan(0.99999).or(motion.z.greaterThan(-0.001));
      const surfaceDepth = isSky
        .select(1, viewZToPerspectiveDepth(motion.z.min(-0.001), this._cameraNearFar.x, this._cameraNearFar.y))
        .toConst();
      const previousDepth = projectionDepth(
        this._reprojection.previousDepthNode.sample(historyUV).r,
        this._cameraNearFar.x,
        this._cameraNearFar.y,
      ).toConst();

      // history validity

      const isValidUV = historyUV.greaterThanEqual(0).all().and(historyUV.lessThanEqual(1).all());
      const isEdge = farthestDepth.sub(closestDepth).greaterThan(this.edgeDepthDiff);
      // Ours: when nobody moves the camera a finger of depth is enough to know that something was in front. A ball that fell along a wall left itself on it.
      const still = uvNode.sub(historyUV).mul(inputSizeF).length().smoothstep(0.05, 0.5).oneMinus(),
        finger = motion.z.negate().div(12).clamp(0.4, 1);
      // Ours: and in the middle of an unbroken surface the old picture has to show that very surface, a tenth of its distance more or less: neither
      // something in front of it nor something behind. A man who had just stepped in front of a palace wore one of its windows on his back.
      const off = surfaceDepth.sub(previousDepth).toConst(),
        tenth = surfaceDepth.oneMinus().mul(0.1).clamp(0.00012, this.depthThreshold).toConst(),
        unbroken = farthestDepth.sub(closestDepth).lessThan(tenth);
      const isDisocclusion = off.greaterThan(mix(1, finger, still).mul(this.depthThreshold)).or(unbroken.and(off.abs().greaterThan(tenth)));
      const hasValidHistory = isValidUV.and(isEdge.or(isDisocclusion.not()));

      // 9-tap Lanczos2 reconstruction and moment accumulation.

      let centerColor, sampleMin, sampleMax;
      const sumColor = vec4(0).toVar();
      const sumWeight = float(0).toVar();
      const moment1 = vec4(0).toVar();
      const moment2 = vec4(0).toVar();
      const squeeze = (c) => c.div(c.r.max(c.g).max(c.b).add(1));
      const plain = vec4(0).toVar();
      // Ours: the brightest of the nine and the one after it, with what the first was worth in the sums.
      const top = float(-1).toVar(),
        next = float(0).toVar(),
        crumb = vec4(0).toVar(),
        worth = vec2(0).toVar();

      // size the kernel in output pixels while the history is valid (FSR 2)

      const kernelScale = hasValidHistory.select(vec2(historyNode.size()).div(inputSizeF).min(1.99), vec2(1)).toConst();

      const offsets = [
        [0, 0],
        [-1, -1],
        [0, -1],
        [1, -1],
        [-1, 0],
        [1, 0],
        [-1, 1],
        [0, 1],
        [1, 1],
      ];

      for (const [x, y] of offsets) {
        const tap = closestTap.add(ivec2(x, y));
        const tapCenter = vec2(tap).add(vec2(0.5).add(this._jitterOffset));
        const away = pIn.sub(tapCenter).toConst(),
          delta = away.mul(kernelScale);
        const d2 = delta.dot(delta);

        // FSR 2's Lanczos2ApproxSq, factored as (1 - d²) (1 - d² / 4)³.
        const taper = d2.mul(0.25).oneMinus().max(0);
        const w = d2.oneMinus().mul(taper.pow2()).mul(taper);

        // Use safeHalfFloat() to prevent NaN, negative and infinite values from propagating.
        // The tap keeps its position for the weight, the read is clamped to the image.
        const c = safeHalfFloat(this.beautyNode.load(tap.clamp(ivec2(0), ivec2(inputSize).sub(1))));

        if (x === 0 && y === 0) {
          centerColor = c;
          sampleMin = c;
          sampleMax = c;
        } else {
          sampleMin = sampleMin.min(c);
          sampleMax = sampleMax.max(c);
        }

        sumColor.addAssign(c.mul(w));
        sumWeight.addAssign(w);

        moment1.addAssign(c);
        const p = away.dot(away).mul(-0.36).add(1).max(0).pow2().toConst();
        plain.addAssign(vec4(c.rgb, 1).mul(p));
        const l = luminance(c.rgb).toConst(),
          first = l.greaterThan(top).toConst();
        next.assign(first.select(top, l.max(next)).max(0));
        crumb.assign(first.select(c, crumb));
        worth.assign(first.select(vec2(w, p), worth));
        top.assign(first.select(l, top));
        moment2.addAssign(c.pow2());
      }

      // Ours: a sliver of sunlit plastic along the rim of a mirror is thinner than a pixel. One pixel in five finds it, and never the
      // same one: beads of light that run along whatever is close to the eye. Where something near ends, a single pixel brighter than
      // all its neighbours is worth as much as the best of them.
      const less = isEdge
          .and(isSky.not())
          .and(motion.z.greaterThan(-6))
          .select(top.sub(next.mul(1.25).add(0.002)).max(0).div(top.max(1e-4)), 0)
          .toConst(),
        gone = crumb.mul(less).toConst();
      sumColor.subAssign(gone.mul(worth.x));
      plain.subAssign(vec4(gone.rgb.mul(worth.y), 0));
      moment1.subAssign(gone);
      moment2.subAssign(crumb.pow2().sub(crumb.sub(gone).pow2()));
      sampleMax.mulAssign(less.oneMinus());

      // Negative lobes can cancel the central lobe. Fall back to the closest
      // sample for motion blending and bound ringing by the local color range.

      const hasCoverage = sumWeight.greaterThan(1e-5);
      const filtered = sumColor.div(sumWeight.max(1e-5)).clamp(sampleMin, sampleMax);
      const currentColor = hasCoverage.select(filtered, centerColor);

      // variance clipping using the moments we just gathered

      const N = float(offsets.length);
      const mean = moment1.div(N);
      const motionFactor = uvNode.sub(historyUV).mul(inputSizeF).length().div(this.maxVelocityLength).saturate();
      const varianceGamma = mix(0.5, 1, motionFactor.oneMinus().pow2());
      const variance = moment2.div(N).sub(mean.pow2()).max(0).sqrt().mul(varianceGamma);
      const minColor = mean.sub(variance);
      const maxColor = mean.add(variance);

      // Ours: read between four pixels, the old picture loses a little edge every frame, and after thirty of them a face that rides
      // along is a smudge. A curve that overshoots (Catmull-Rom, sixteen pixels in four loads and four reads) keeps it sharp. Lamps are
      // squeezed first, or they would dig a dark ring around themselves. And the result never leaves the range of the four pixels
      // around the point: what the memory adds to itself comes back a frame later, and a railing against the sky grew white as neon.

      const historySize = vec2(historyNode.size()).toConst();
      const place = historyUV.mul(historySize).toConst(),
        corner = place.sub(0.5).floor().add(0.5).toConst(),
        f = place.sub(corner).toConst();
      const w0 = f.mul(f.mul(f.mul(-0.5).add(1)).sub(0.5)).toConst(),
        w3 = f.mul(f).mul(f.mul(0.5).sub(0.5)).toConst();
      const w1 = f.mul(f).mul(f.mul(1.5).sub(2.5)).add(1).toConst(),
        w2 = f.mul(f.mul(f.mul(-1.5).add(2)).add(0.5)).toConst(),
        w12 = w1.add(w2).toConst();
      const p0 = corner.sub(1).div(historySize).toConst(),
        p3 = corner.add(2).div(historySize).toConst(),
        p12 = corner.add(w2.div(w12)).div(historySize).toConst();
      const remembered = vec3(0).toVar(),
        before = vec3(0).toVar(),
        all = float(0).toVar(),
        least = vec3(1).toVar(),
        most = vec3(0).toVar();
      const moving = uvNode.sub(historyUV).mul(inputSizeF).length().smoothstep(0.05, 0.5).toConst();

      for (const [x, y, wx, wy] of [
        [0, 0, w1.x, w1.y],
        [1, 0, w2.x, w1.y],
        [0, 1, w1.x, w2.y],
        [1, 1, w2.x, w2.y],
      ]) {
        const c = squeeze(
            safeHalfFloat(historyNode.load(ivec2(corner).add(ivec2(x, y)).clamp(ivec2(0), ivec2(historySize).sub(1)))).rgb.toConst(),
          ).toConst(),
          w = wx.mul(wy).toConst();
        remembered.addAssign(c.mul(w));
        before.addAssign(c);
        all.addAssign(w);
        least.assign(least.min(c));
        most.assign(most.max(c));
      }

      for (const [x, y, wx, wy] of [
        [p12.x, p0.y, w12.x, w0.y],
        [p0.x, p12.y, w0.x, w12.y],
        [p3.x, p12.y, w3.x, w12.y],
        [p12.x, p3.y, w12.x, w3.y],
      ]) {
        const w = wx.mul(wy).toConst();
        const c = squeeze(safeHalfFloat(historyNode.sample(vec2(x, y))).rgb.toConst()).toConst();
        remembered.addAssign(c.mul(w));
        before.addAssign(c);
        all.addAssign(w);
      }

      remembered.assign(remembered.div(all).clamp(least, most));
      const brighter = isSky.select(1, flare).toConst();
      const historyColor = vec4(
        remembered.rgb.div(remembered.r.max(remembered.g).max(remembered.b).min(0.9995).oneMinus()).mul(brighter),
        1,
      ).toConst();
      const known = hasValidHistory.select(historyNode.sample(historyUV).a, 0).toConst();
      const clippedHistoryColor = clipAABB(mean.clamp(minColor, maxColor), historyColor, minColor, maxColor);

      // Current weight. Under TAAU a single input frame covers less of
      // the output grid, so the baseline current weight is lower than
      // in standard TRAA to give the accumulator more frames to fill
      // in sub-pixel detail. Motion still biases toward the current
      // frame to keep disoccluded and fast-moving pixels responsive.

      const currentLuma = luminance(currentColor.rgb);
      const meanLuma = luminance(mean.rgb).toConst();
      const thinFeature = currentLuma.sub(meanLuma).abs().div(meanLuma).smoothstep(0, 0.2);

      // Gate the lock by a two-sided depth change check. The
      // existing `isDisocclusion` is one-sided (only fires when
      // the scene moves farther), but new geometry appearing
      // closer also makes the history stale.
      const isDepthChanged = surfaceDepth.sub(previousDepth).abs().greaterThan(this.depthThreshold);
      const canLock = isValidUV.and(isDepthChanged.not());

      // Ours: a lamp that has moved on leaves a bright memory over dark trees, and trees have detail enough to be "locked", so the
      // memory stayed for a second as a squiggle of light. While the picture moves, what is remembered may outshine what is seen
      // around it only a little.
      const brightest = luminance(sampleMax.rgb).mul(2).add(0.004).toConst(),
        darkest = luminance(sampleMin.rgb).mul(0.5).toConst(),
        old = luminance(historyColor.rgb).toConst();
      // Ours: the same goes for a still camera in a room where a ball flies: the shadow it leaves on a white board is nobody's movement, and the board kept crumbs of it.
      const alive = moving.max(restless).toConst();
      const strange = old.smoothstep(brightest, brightest.mul(2)).max(old.smoothstep(darkest.mul(0.5), darkest.add(1e-6)).oneMinus());
      // a wall under a street lamp does not change with the sky as much as the others: while the light jumps, memory stays within what is seen now
      const lock = canLock
        .select(thinFeature, float(0))
        .mul(alive.mul(strange).oneMinus())
        .mul(flare.log2().abs().smoothstep(0.03, 0.2).oneMinus());
      const lockedHistoryColor = mix(clippedHistoryColor, historyColor, lock);

      // Ours: a road slides under the shadow of whoever rides on it. Its memory is right in place and wrong in light, and at the edge
      // it was believed for a frame or two: steps, and crumbs of shadow left behind. If a whole patch of an unbroken surface was
      // brighter a moment ago than the brightest thing in it now, or darker than the darkest, only the present counts, drawn as smoothly
      // as one frame can. The soft edge of a far shadow is all grain in a single frame, but the truth lies between its grains.
      const squeezed = luminance(before).div(8).toConst(),
        then = squeezed
          .mul(brighter)
          .div(squeezed.mul(brighter.sub(1)).add(1))
          .add(1e-4)
          .toConst();
      const turned = then
        .div(luminance(squeeze(sampleMax.rgb)).add(1e-4))
        .max(luminance(squeeze(sampleMin.rgb)).add(1e-4).div(then))
        .log2()
        .smoothstep(0.05, 0.4)
        .mul(alive)
        .mul(isEdge.select(0, 1))
        .toConst();

      // Scale coverage by the pixel area ratio and reject nonpositive sums.

      const sampleWeight = hasCoverage.select(sumWeight.mul(kernelScale.x.mul(kernelScale.y)), 0);

      // Ours: the original gives every new frame the same small say, also when all it has to add to is one frame old: the grain of the
      // first look stayed for a second wherever somebody had just moved away. Alpha now remembers how much was seen, and the first
      // frames are averaged as equals.

      // And in those first frames nobody looks through a keyhole: what has just come out from behind a wheel or a trunk is drawn from the
      // whole neighbourhood, or it is a comb of pixels that were seen and pixels that were guessed.

      const young = hasValidHistory.select(known, 0).smoothstep(0.04, 0.22).oneMinus().toConst(),
        say = mix(sampleWeight, 1, young).toConst();
      const seen = known.mul(turned.oneMinus()).add(say.mul(this.currentFrameWeight)).toConst();

      // Ours: a page that flies past a wall lends its colour to the pixels along its edge, and once it was gone the wall, being full of
      // detail, kept it: a dotted line for every frame of the flight. Where something passes in front of a still thing, what is
      // written now is worth next to nothing a frame later.
      const own = this.velocityNode
        .load(closestTap.clamp(ivec2(0), ivec2(inputSize).sub(1)))
        .xy.mul(inputSizeF)
        .mul(0.5)
        .length();
      const passing = moving.mul(own.smoothstep(0.2, 0.8).oneMinus()).mul(isEdge.select(1, 0)).toConst();
      const currentWeight = hasValidHistory
        .and(known.greaterThan(1e-4))
        .select(say.mul(this.currentFrameWeight).div(seen.max(1e-4)).add(motionFactor).saturate(), 1)
        .toConst();

      // Ours: a road that runs under the wheels gets no second look, and one narrow look leaves a comb: every other pixel sharp, the
      // others made up. What goes by that fast is drawn from one frame, as softly as one frame can: a real shutter would do worse.
      const pastless = motion.w.lessThan(-1e-3).select(1, 0).toConst(),
        rushing = motionFactor.smoothstep(0.08, 0.32).max(pastless).toConst();

      const whole = plain.rgb.div(plain.a.max(1e-4)).toConst(),
        now = vec4(mix(currentColor.rgb, whole, young), currentColor.a);

      return vec4(
        mix(flickerReduction(now, lockedHistoryColor, currentWeight).rgb, whole, turned.max(rushing)),
        seen.clamp(0, 1).mul(passing.max(pastless).mul(0.985).oneMinus()),
      );
    });

    // materials

    const sharedContext = context(builder.getSharedContext());

    this._resolveMaterial.contextNode = sharedContext;
    this._resolveMaterial.fragmentNode = resolve();

    this._seedMaterial.contextNode = sharedContext;
    this._seedMaterial.fragmentNode = vec4(this.beautyNode.sample(uv()).rgb, 0);

    return this._textureNode;
  }

  dispose() {
    super.dispose();

    this._historyRenderTarget.dispose();
    this._resolveRenderTarget.dispose();

    this._reprojection.dispose();

    this._resolveMaterial.dispose();
    this._seedMaterial.dispose();
  }
}

export default TAAUNode;

const _haltonOffsets = /*@__PURE__*/ haltonSequence(2, 3, 32);

/** Ours: a thing that a frame ago was further away than anything can travel has not travelled, it was put there: the close model of a car that is used again for the
 *  next car, a man who starts his walk over. To the shutter it was a smear across the street, one frame long. */
const follow = velocity.update;
velocity.update = function (frame) {
  follow.call(this, frame);
  const was = this.previousModelWorldMatrix.value.elements,
    is = frame.object.matrixWorld.elements;
  if (Math.hypot(was[12] - is[12], was[13] - is[13], was[14] - is[14]) > 2)
    this.previousModelWorldMatrix.value.copy(frame.object.matrixWorld);
};

/** How much of its way across the picture the shutter sees: less for what is small and has to be read while it flies. `userData.shutter` of the object.
 *  Below zero when it has no past (`userData.past` is false): a sheet of paper and a wing are bent by hand at every frame, nobody knows where a point of theirs was a frame ago,
 *  and whoever trusted the memory of what is behind them got a dotted border. */
const hold = uniform(1).onObjectUpdate(
  ({ object }) => Math.max(0.004, object?.userData.shutter ?? 1) * (object?.userData.past === false ? -1 : 1),
);

/** What one can look through leaves nothing of its own: a puff from the exhaust, still in the air, told the number plate behind it to run away with the road. */
const counts = Fn((_, builder) => {
  const m = builder.material;
  return !m?.transparent ? hold : m.blending === AdditiveBlending ? float(0) : step(0.5, output.a).mul(hold);
});

/** What a surface leaves for the next frame: how it moved on the screen, and how far from the eye it was before. */
export const motion = Fn((_, builder) => {
  if (builder.material?.name !== "Background.material")
    return vec4(velocity, velocity.previousCameraViewMatrix.mul(velocity.previousModelWorldMatrix).mul(positionPrevious).z, counts());

  // The ball the sky is painted on sits in the middle of the world, and three asks how far that point has gone: the moon ran along with a street corner,
  // and every frame put a second one next to it. The sky only turns, whoever moves, and nobody films it for so long that it leaves a trail.
  const at = vec4(positionLocal, 0),
    is = velocity.currentProjectionMatrix.mul(cameraViewMatrix).mul(at),
    was = velocity.previousProjectionMatrix.mul(velocity.previousCameraViewMatrix).mul(at);
  return vec4(is.xy.div(is.w).sub(was.xy.div(was.w)).add(velocity.mul(0)), 0, 0);
})();

export const taau = (beautyNode, depthNode, velocityNode, camera) =>
  new TAAUNode(convertToTexture(beautyNode), depthNode, velocityNode, camera);
