"""Unpack face.json where the other steps look for it. python measures.py <W>

face.json holds her face as numbers: nine landmarks of the source head (src), where they really are on her (dst), and the
position of the camera in each photograph. They come from one least squares solve over 60 points picked by hand on four
private photographs, with symmetry and a soft prior on the source. Only the numbers live here, never the pictures.
"""

import sys, json
from os.path import join, dirname, abspath
import numpy as np

W = sys.argv[1]
d = json.load(open(join(dirname(abspath(__file__)), "face.json")))
np.savez(join(W, "fit.npz"), names=d["names"], src=np.array(d["src"]), dst=np.array(d["dst"]))
json.dump(d["cameras"], open(join(W, "cams.json"), "w"))
