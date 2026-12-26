# The metal of bronze.py as plain numbers in the axes of the game, for refit.mjs.   uv run --with numpy python plain.py <work>
import sys, json, numpy as np

W = sys.argv[1]
b = np.load(f"{W}/bronze.npz")
turn = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]].ravel().round(5).tolist()
json.dump(
    dict(P=turn(b["P"]), N=turn(b["N"]), U=np.c_[b["U"][:, 0], 1 - b["U"][:, 1]].ravel().round(6).tolist(), I=b["I"].ravel().tolist()),
    open(f"{W}/bronze.json", "w"),
)
