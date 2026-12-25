"""What they do: walking, waiting, talking, driving. Written once on Luca's skeleton, worn by every body of cast.py.
   blender -b --factory-startup -P tools/blender/folk/moves.py -- <luca.blend> <out dir> [names]
A move is a list of rotations in world axes, away from the pose the body is born in, plus where the pelvis is: no lengths in it, so a short
woman and a tall man can both use it. Walk and run are Luca's (Quaternius, CC0, calmed down); all the others are keyed here."""
import sys, os, math
import numpy as np
BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]
PARENT = [-1, 0, 1, 2, 3, 4] + [k for o in (6, 14) for k in (3, o, o + 1, o + 2, 0, o + 4, o + 5, o + 6)]
HIP = .995


def mats(H, clip, phase):
    """Rotation and place of every bone at a point of the loop, for a skeleton whose joints rest at H."""
    Q, P = clip["Q"], clip["P"]; n = len(Q); x = (phase % 1) * n; i = int(x) % n; k = x - int(x); q = Q[i] * (1 - k) + Q[(i + 1) % n] * k; q /= np.linalg.norm(q, axis=1)[:, None]; w, a, b, c = q.T
    R = np.stack([1 - 2 * (b * b + c * c), 2 * (a * b - c * w), 2 * (a * c + b * w), 2 * (a * b + c * w), 1 - 2 * (a * a + c * c), 2 * (b * c - a * w), 2 * (a * c - b * w), 2 * (b * c + a * w), 1 - 2 * (a * a + b * b)], 1).reshape(-1, 3, 3); pos = np.zeros((len(q), 3)); off = P[i] * (1 - k) + P[(i + 1) % n] * k
    for j, p in enumerate(PARENT): pos[j] = H[0] + off * (H[0][2] / HIP) if p < 0 else pos[p] + R[p] @ (H[j] - H[p])
    return R, pos


def skin(z, L, clip, phase):
    global PARENT
    if "parent" in z: PARENT = list(z["parent"])
    H = z["H"]; R, pos = mats(H, clip, phase); V, J, W = z[f"V{L}"], z[f"J{L}"], z[f"W{L}"]; out = np.zeros_like(V)
    for k in range(4): j = J[:, k]; out += W[:, k:k + 1] * (np.einsum("nij,nj->ni", R[j], V - H[j]) + pos[j])
    return out


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; SRC, OUT, ONLY = A[0], A[1], A[2:]; sys.argv = sys.argv[:sys.argv.index("--")]; os.makedirs(OUT, exist_ok=True)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../luca"))
    import bpy; from mathutils import Matrix, Vector, Quaternion
    import fk, act; from act import Ctl, rot, X, Y, Z; act.hang = lambda p: Matrix.Identity(4)
    bpy.ops.wm.open_mainfile(filepath=SRC); rig = bpy.data.objects["rig"]; sk = fk.Skeleton(rig); S = bpy.context.scene; tau = 2 * math.pi

    def save(name, frames, fps, stride=0.0, loop=True):
        """frames: (rotations by bone, pelvis offset)."""
        if ONLY and name not in ONLY: return
        Q = np.array([[list(Matrix(g[b]).to_quaternion()) for b in BONES] for g, _ in frames]); P = np.array([o for _, o in frames])
        for i in range(1, len(Q)): Q[i][(Q[i] * Q[i - 1]).sum(1) < 0] *= -1
        np.savez_compressed(f"{OUT}/{name}.npz", Q=Q, P=P, fps=fps, stride=stride); print("MOVE", name, len(frames), "frames", round(len(frames) / fps, 2), "s")
    def of(p): g, pos = p.solve(); return g, np.array(pos["pelvis"] - sk.head["pelvis"])
    def loop(name, seconds, fps, f): n = int(round(seconds * fps)); save(name, [of(f(i / n).pose()) for i in range(n)], fps)
    def bump(t, a, b, soft=.25):
        """Up, stay, down: 0 outside a..b, 1 in the middle."""
        x = (t - a) / (b - a); return 0. if x <= 0 or x >= 1 else act.ease(min(1, min(x, 1 - x) / soft))

    # ---- from the library: read what the rig does, frame by frame
    def played(action, step):
        a = bpy.data.actions[action]; rig.animation_data_create(); rig.animation_data.action = a
        if getattr(a, "slots", None): rig.animation_data.action_slot = a.slots[0]
        out = []
        for f in range(0, int(a.frame_range[1]), step):
            S.frame_set(f); g = {b.name: b.matrix.to_3x3() @ rig.data.bones[b.name].matrix_local.to_3x3().inverted() for b in rig.pose.bones}; out.append((g, np.array(rig.pose.bones["pelvis"].head - sk.head["pelvis"])))
        return out
    def ctl(g, off):
        """The same moment as something one can still direct."""
        p = fk.Pose(sk); p.offset = Vector(off)
        for n in sk.order:
            par = sk.parent[n]
            if par: p.local[n] = Matrix(g[par]).transposed() @ Matrix(g[n])
        return Ctl.of(p)
    walk = played("walk", 2); save("walk", walk, 15, 1.54); jog = played("jog", 2)
    def gait(name, f): out = []; [out.append(of(f(ctl(*w), i / len(walk)).pose())) for i, w in enumerate(walk)]; save(name, out, 15, 1.54)
    sh = {s: np.array(sk.head["upperarm_" + s]) for s in "lr"}; hip = np.array(sk.head["pelvis"])
    def at(c, s, d, frm="chest"):   # a hand, from the shoulder it hangs from, carried by the body
        g, pos = c.pose().solve(); return np.array(pos["upperarm_" + s] if frm == "chest" else pos["pelvis"]) + np.array(d, float)
    def stroll(c, t):               # hands behind the back, like everybody's grandfather
        c.spine(5); c.bend("head", -3); c.hand("r", at(c, "r", (.05, .165, .03), "hip"), (.75, .15, -.55), (0, 1, .1), (-1, .55, 0)); c.hand("l", at(c, "l", (-.06, .185, .00), "hip"), (-.75, .15, -.6), (0, 1, .1), (1, .55, 0)); return c
    gait("stroll", stroll)
    def run():                      # the library runs with straight arms, a runner carries his folded: from the hip to the chin
        cs = [ctl(*w) for w in jog]; sw = {s: np.array([-(c.v["hand_" + s][1] - c.pose().solve()[1]["upperarm_" + s][1]) for c in cs]) for s in "lr"}; out = []
        for i, c in enumerate(cs):
            for s, sg in (("l", 1), ("r", -1)):
                k = (sw[s][i] - sw[s].min()) / np.ptp(sw[s]); a, b = np.array((sg * .10, .03, -.335)), np.array((-sg * .07, -.335, -.115)); c.hand(s, at(c, s, a * (1 - k) + b * k + [sg * .02 * math.sin(math.pi * k), 0, -.03 * math.sin(math.pi * k)]), (-sg * (.1 + .4 * k), -1 + .3 * k, -.1 + 1.0 * k), (-sg, 0, 0), (sg * .35, 1, -.25)); c.fingers(s, .75)
            out.append(of(c.pose()))
        save("run", out, 15, 2.75)
    run()
    def bags(c, t):
        for s, sg in (("l", 1), ("r", -1)): a = math.cos(tau * t) * sg; c.hand(s, at(c, s, (sg * .075, -.02 + .045 * a, -.505)), (0, -.12, -1), (-sg, .1, 0), (sg * .4, 1, 0)); c.fingers(s, .7)
        return c.spine(2)
    gait("bags", bags)
    def lead(c, t): c.hand("r", at(c, "r", (-.02, -.25 + .015 * math.sin(tau * 2 * t), -.36)), (.05, -1, -.12), (.3, 0, -1), (-.6, .9, -.4)); return c
    gait("lead", lead)

    # ---- standing: the weight is always on one leg, and now and then it changes
    def stand(load=.8, out=0., step=.06):
        """load: 1 all on the left leg, -1 all on the right one."""
        c = Ctl.of(fk.stand_pose(sk)); c.move(.052 * load, 0, -.010 * abs(load)); c.bend("pelvis", roll=-4.5 * load); c.spine(roll=6 * load); c.bend("neck_01", roll=-1.5 * load)
        for s, sg in (("l", 1), ("r", -1)):
            free = max(0, -load * sg); c.foot(s, by=[sg * (.012 + out + .02 * free), -step * free, 0], yaw=sg * (9 + 13 * free), knee=(sg * (.12 + .3 * free), -1, 0))
        return c
    def breathe(c, t, n=2): b = math.sin(tau * t * n); c.bend("spine_03", -.7 * b); [c.bend(f"clavicle_{s}", roll=-.5 * b * (1 if s == "l" else -1)) for s in "lr"]; return c
    def pocket(c, s): sg = 1 if s == "l" else -1; c.hand(s, at(c, s, (sg * .132, -.055, -.005), "hip"), (-sg * .25, -.35, -1), (-sg, .25, 0), (sg * 1, .75, 0)); return c.fingers(s, .2)
    def on_hip(c, s): sg = 1 if s == "l" else -1; c.hand(s, at(c, s, (sg * .185, -.03, .085), "hip"), (-sg * .55, -.9, -.45), (-sg * .9, .4, .2), (sg * 1, .45, 0)); return c.fingers(s, .25)
    def phone(t):                   # reading a phone, thumb going
        c = breathe(stand(.8 + .12 * math.sin(tau * t)), t); c.spine(5); c.bend("neck_01", 9); c.bend("head", 13 + 1.5 * math.sin(tau * 2 * t), 5 + 2 * math.sin(tau * t)); c.hand("r", at(c, "r", (.13, -.285 + .004 * math.sin(tau * 9 * t), -.135)), (.35, -.75, .55), (.1, .55, .8), (-.8, .4, -1)); c.fingers("r", .45); return pocket(c, "l")
    loop("phone", 8, 10, phone)
    def lookup(t):                  # hands in the pockets, all that stone overhead
        c = breathe(stand(-.7 + .2 * math.sin(tau * t)), t); c.spine(-7); c.bend("neck_01", -9); c.bend("head", -12 + 3 * math.sin(tau * t), 11 * math.sin(tau * t + .8)); return pocket(pocket(c, "l"), "r")
    loop("lookup", 9, 8, lookup)
    def wait(t):                    # is it coming? a look down the road, a look at nothing
        g = bump(t, .08, .42) - .7 * bump(t, .58, .86); c = breathe(stand(.75 * math.cos(tau * t) if False else .7), t); c.spine(1, 9 * g); c.bend("neck_01", 0, 14 * g); c.bend("head", 1, 30 * g); c.move(0, -.012 * abs(g), 0); return pocket(pocket(c, "l"), "r")
    loop("wait", 11, 10, wait)
    def folded(c):
        g, pos = c.pose().solve(); k = np.array(pos["spine_03"]) + np.array(g["spine_03"] @ Vector((0, -.215, .035))); c.hand("l", k + [-.115, -.035, .030], (-.9, .2, .35), (0, 1, .15), (.6, -.15, -1)); c.hand("r", k + [.125, .0, -.035], (.9, .25, .25), (0, 1, .1), (-.6, -.15, -1)); return c.fingers("l", .3).fingers("r", .3)
    def arms(t):                    # arms folded on the door of his own shop
        g = bump(t, .3, .6); c = breathe(stand(-.75), t); c.spine(-3); c.bend("head", 2 - 4 * g, 16 * g - 5); return folded(c)
    loop("arms", 10, 8, arms)
    def cup(t):                     # a coffee, one sip in the middle of nothing
        g = bump(t, .35, .62, .34); c = breathe(stand(.75), t); c.spine(2 - 5 * g); c.bend("head", 6 - 15 * g, 8 * (1 - g)); a, b = np.array(at(c, "r", (.09, -.27, -.23))), np.array(c.pose().solve()[1]["head"]) + [-.035, -.165, -.035]; k = a * (1 - g) + b * g + [-.03 * math.sin(math.pi * g), -.03 * math.sin(math.pi * g), 0]; c.hand("r", k, np.array((.55, -.8, .15)) * (1 - g) + np.array((.8, .1, .6)) * g, np.array((.75, .6, 0)) * (1 - g) + np.array((.2, .95, -.2)) * g, (-.8, .3, -1)); c.fingers("r", .55); return pocket(c, "l")
    loop("cup", 9, 10, cup)
    def chat(t):                    # somebody who talks with his hands, that is, somebody
        a, b, e = bump(t, .04, .40), bump(t, .30, .66), bump(t, .68, .97); w = math.sin(tau * 8 * t); c = breathe(stand(.8 - .5 * b), t); c.spine(4 * a - 2 * b, 6 * (a - e)); c.bend("head", 3 * w * (a + e) * .8, 9 * (b - a), 4 * (a - b))
        r0, r1 = np.array(at(c, "r", (.02, -.12, -.43))), np.array(at(c, "r", (-.03, -.33, -.13 + .045 * w))); l0, l1 = np.array(at(c, "l", (-.02, -.12, -.43))), np.array(at(c, "l", (.04, -.33, -.15 - .045 * w))); kr, kl = max(a, .9 * e), max(b, .95 * e)
        c.hand("r", r0 * (1 - kr) + r1 * kr, (.15, -.75 - .2 * kr, -.9 + 1.2 * kr), (.7, .1 + .3 * kr, .55 * kr + .05), (-.7, .6, -.8)); c.hand("l", l0 * (1 - kl) + l1 * kl, (-.15, -.75 - .2 * kl, -.9 + 1.2 * kl), (-.7, .1 + .3 * kl, .55 * kl + .05), (.7, .6, -.8)); c.fingers("r", .35 - .2 * kr); return c.fingers("l", .35 - .2 * kl)
    loop("chat", 8, 12, chat)
    def listen(t):                  # one hand on the hip; he nods, he has heard it before
        n = bump(t, .30, .44) * math.sin(tau * 14 * t) + bump(t, .74, .86) * math.sin(tau * 14 * t); c = breathe(stand(-.85), t); c.spine(-2, -4); c.bend("head", 2 + 6 * n, 5 * math.sin(tau * t), 5); c.hand("l", at(c, "l", (-.01, -.09, -.48)), (-.05, -.25, -1), (-1, .25, 0), (.4, 1, 0)); return on_hip(c, "r")
    loop("listen", 8, 10, listen)
    def photo(t):                   # both hands on the phone, elbows in, one step back in the mind
        p = 7 * math.sin(tau * t); c = breathe(stand(.35, .02), t); c.spine(-4, p * .6); c.bend("head", -7 + 2 * math.sin(tau * 2 * t), p * .3); g, pos = c.pose().solve(); R = Matrix(g["spine_03"]); h = np.array(pos["head"]); f = R @ Vector((0, -.345, .055)); s_ = R @ Vector((.062, 0, 0))
        c.hand("r", h + np.array(f) - np.array(s_) + [0, 0, .004], (.35, -.45, .85), (.75, .3, .1), (-.55, -.1, -1)); c.hand("l", h + np.array(f) + np.array(s_), (-.35, -.45, .85), (-.75, .3, .1), (.55, -.1, -1)); return c.fingers("r", .5).fingers("l", .5)
    loop("photo", 8, 8, photo)
    def point(t):                   # up there, no, higher
        g = bump(t, .06, .62, .22); w = math.sin(tau * 5 * t) * g; c = breathe(stand(-.7), t); c.spine(-3 * g, 12 * g); c.bend("neck_01", -5 * g); c.bend("head", -9 * g, 9 * g - 14 * bump(t, .66, .96)); a, b = np.array(at(c, "l", (.0, -.07, -.49))), np.array(at(c, "l", (.16, -.40 + .02 * w, .26 + .03 * w))); k = a * (1 - g) + b * g + np.array([.06, -.12, 0]) * math.sin(math.pi * g); c.hand("l", k, np.array((0, -.25, -1)) * (1 - g) + np.array((.3, -.8, .55)) * g, np.array((-1, .2, 0)) * (1 - g) + np.array((-.6, 0, -.7)) * g, (.6, .8, -.6)); c.fingers("l", .3 + .1 * g)
        return pocket(c, "r")
    loop("point", 9, 10, point)
    def sell(t):                    # a bunch in the crook of the arm, one flower always on its way to somebody
        g = bump(t, .10, .46) + bump(t, .60, .92) * .8; c = breathe(stand(.6 * math.cos(tau * t)), t); c.spine(3 + 4 * g, -8 * g); c.bend("head", 1, 14 * math.sin(tau * t) - 6 * g); c.hand("l", at(c, "l", (-.10, -.235, -.21)), (-.75, -.55, .30), (-.2, .8, .3), (.8, .3, -1)); c.fingers("l", .6); a, b = np.array(at(c, "r", (.10, -.25, -.22))), np.array(at(c, "r", (-.02, -.43, -.10))); c.hand("r", a * (1 - g) + b * g, (.1, -.9, .25), (.8, .1, .1), (-.7, .5, -.9)); return c.fingers("r", .75)
    loop("sell", 9, 10, sell)
    def beat(t):                    # a carpet over the railing: back, wait, and down it comes
        k = t * 5 % 1; up = act.ease(min(1, k / .55)) if k < .55 else max(0, 1 - ((k - .55) / .17) ** 2) if k < .72 else 0; c = stand(.2, .03); c.spine(13 - 13 * up, 8 - 24 * up); c.bend("head", 10 - 4 * up, 4 + 10 * up); a, b = np.array(at(c, "r", (.08, -.47, -.13))), np.array(at(c, "r", (-.15, -.03, .27))); q = a * (1 - up) + b * up; c.hand("r", q, np.array((.1, -1, -.5)) * (1 - up) + np.array((.0, .1, 1)) * up, (.95, 0, .1), (-1, .2, -.3)); c.fingers("r", .9); c.hand("l", at(c, "l", (-.02, -.36, -.40)), (-.1, -1, -.2), (0, .1, -1), (.9, .3, -.6)); return c.fingers("l", .6)
    loop("beat", 5.2, 15, beat)
    def sweep(t):                   # the piece of pavement in front of one's own door
        a = math.sin(tau * 3 * t); c = stand(.25 * a, .03); c.spine(15, 9 * a); c.bend("head", 9, -6 * a); c.hand("r", at(c, "r", (.10 + .05 * a, -.24, -.12)), (.5, -.8, .1), (.5, .5, -.4), (-1, .3, -.4)); c.hand("l", at(c, "l", (-.10 + .16 * a, -.33, -.38)), (-.5, -.8, -.2), (-.5, .5, -.4), (1, .3, -.4)); return c.fingers("l", .85).fingers("r", .85)
    loop("sweep", 5.4, 15, sweep)
    # ---- sitting
    def sit(h, feet=-.42, open_=.12, lean=8, back=0.):
        c = Ctl.of(fk.stand_pose(sk)); c.move(0, back, h - hip[2]); c.bend("pelvis", -14); c.spine(lean); c.bend("neck_01", -2); c.bend("head", 6 - lean * .35)
        for s, sg in (("l", 1), ("r", -1)): c.foot(s, pos=(sg * open_, feet + (.05 if s == "r" else 0), .10), yaw=sg * 8, knee=(sg * .15, -1, .7))
        return c
    def joints(c): g, pos = c.pose().solve(); return {k: np.array(v) for k, v in pos.items()}
    J0 = {k: np.array(v) for k, v in sk.head.items()}; UP, FORE = np.linalg.norm(J0["upperarm_l"] - J0["lowerarm_l"]), np.linalg.norm(J0["lowerarm_l"] - J0["hand_l"])
    def slump(h, feet, open_, elbows, lo, hi, tilt=-16):
        """Somebody whose weight goes through his elbows: the back bends, most of it between the shoulder blades, until they rest on something."""
        def at_(k): c = sit(h, feet, open_, 0); c.bend("pelvis", tilt + 14); c.bend("spine_01", .24 * k); c.bend("spine_02", .36 * k); c.bend("spine_03", .40 * k); return c
        def off(k): j = joints(at_(k)); return np.linalg.norm(elbows(j, "l", 1) - j["upperarm_l"]) - UP
        ks = np.linspace(lo, hi, 25); k = min(ks, key=lambda k: abs(off(k))); print("SLUMP", round(float(k)), "deg, misses by", round(float(off(k)) * 1000), "mm"); return at_(k), k
    def rest(c, s, elbow, along, palm=(0, 0, -1), curl=.25):
        """Elbow there, forearm that way."""
        j = joints(c); a = np.array(along, float); a /= np.linalg.norm(a); u = j["upperarm_" + s]; d = elbow - u; e = u + d / np.linalg.norm(d) * UP; h = e + a * FORE; w = h - u; w /= np.linalg.norm(w); c.hand(s, h, tuple(a + [0, 0, -.25]), palm, tuple((e - u) - w * ((e - u) @ w))); return c.fingers(s, curl)
    knee = lambda j, s, sg: j["thigh_" + s] * .30 + j["calf_" + s] * .70 + [0, 0, .082]
    def telling(name, h, feet):     # forearms on the thighs, hands between the knees; one of them has something to say and goes up with it
        base, k = slump(h, feet, .16, knee, 20, 95)
        def f(t):
            g = bump(t, .1, .6); w = math.sin(tau * 6 * t) * g; c = breathe(base.copy(), t); c.bend("neck_01", -.16 * k); c.bend("head", -.34 * k + 2 * w, 13 + 9 * math.sin(tau * t)); j = joints(c)
            rest(c, "r", knee(j, "r", -1), (.42, -.86, -.30), (.75, .25, -.6), .3); d = np.array((-.42, -.86, -.27)) * (1 - g) + np.array((-.12 + .10 * w, -.80, .62 + .12 * w)) * g; return rest(c, "l", knee(j, "l", 1), d, tuple(np.array((-.75, .25, -.6)) * (1 - g) + np.array((-.7, .1, .7)) * g), .3 - .12 * g)
        loop(name, 8, 10, f)
    def idle(name, h, feet):        # both hands flat on the edge, shoulders up by the ears: looking at whoever goes by
        def f(t):
            c = breathe(sit(h, feet=feet, open_=.10, lean=0), t); c.bend("pelvis", -5); c.bend("spine_01", 7); c.bend("spine_02", 9); c.bend("spine_03", 5); c.bend("neck_01", -4); c.bend("head", -7 + 3 * math.sin(tau * t), -15 + 14 * math.sin(tau * t + 1))
            for s, sg in (("l", 1), ("r", -1)): c.bend("clavicle_" + s, roll=-7 * sg); c.hand(s, (sg * .255, .055, h - .052), (sg * .55, -.8, -.12), (0, 0, -1), (sg * .35, 1, 0)); c.fingers(s, -.12)
            return c
        loop(name, 9, 8, f)
    telling("seat_a", .535, -.44); idle("seat_b", .535, -.50)      # on a bench
    telling("perch_a", .63, -.42); idle("perch_b", .63, -.46)      # on a rim a hand higher: the feet still reach the ground
    # on a flight of steps, feet two steps below: the origin is on the step where the feet are, the seat .32 above it
    telling("step_a", .405, -.62)
    def lounge():                   # elbows on the step above
        el = lambda j, s, sg: np.array((sg * .27, .27, .525)); base, k = slump(.405, -.72, .11, el, -40, 20, -24)
        def f(t):
            c = breathe(base.copy(), t); c.bend("neck_01", 6); c.bend("head", 2 + 3 * math.sin(tau * t), -18 + 12 * math.sin(tau * t + 1))
            for s, sg in (("l", 1), ("r", -1)): rest(c, s, el(None, s, sg), (-sg * .42, -.9, -.06), (-sg * .2, 0, -1), .2)
            return c
        loop("step_b", 9, 8, f)
    lounge()
    def drive(t, wheel=(0, -.47, .905), pelvis=.665, r=.180, ape=False):
        """The root is under the seat; the wheel is where the car keeps it."""
        c = Ctl.of(fk.stand_pose(sk)); c.move(0, .02 if not ape else 0., pelvis - hip[2]); c.bend("pelvis", -24 if not ape else -8); c.spine(12 if not ape else 14); c.bend("neck_01", 7 if not ape else -2); c.bend("head", 3 + 1.2 * math.sin(tau * t), 5 * math.sin(tau * t + 1) + 9 * bump(t, .55, .72)); a = 3.5 * math.sin(tau * t) + 2 * math.sin(tau * 3 * t)
        for s, sg in (("l", 1), ("r", -1)):
            k = math.radians(sg * a + 14); w = np.array(wheel, float) + (np.array([sg * r * math.cos(k), .42 * r * math.sin(k) * sg * sg, .9 * r * math.sin(k)]) if not ape else np.array([sg * .262, .012 * sg * a / 4, .0])); c.hand(s, w + ([sg * .015, .085, -.015] if not ape else [0, .085, .030]), (-sg * .35, -.85, .30) if not ape else (-sg * .1, -1, -.15), (-sg * .55, -.35, -.75) if not ape else (0, .1, -1), (sg * .8, .5, -.75)); c.fingers(s, .8)
            c.foot(s, pos=(sg * (.12 if not ape else .17), -.62 if not ape else -.30, .37 if not ape else .50), yaw=sg * 6, pitch=-32 if not ape else -6, knee=(sg * .35, -.6, 1))
        return c
    loop("drive", 8, 8, drive); loop("drive_ape", 8, 8, lambda t: drive(t, (0, -.36, 1.0), .755, ape=True))
