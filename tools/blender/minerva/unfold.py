# Unfolds the low head into one sheet, in large pieces.   uv run --with xatlas --with numpy python unfold.py <work folder>
import sys, numpy as np, xatlas
W = sys.argv[1]; d = np.load(f"{W}/low.npz"); P, I = d["P"], d["I"]; at = xatlas.Atlas(); at.add_mesh(P, I.astype("u4"))
c = xatlas.ChartOptions(); c.max_iterations = 4; c.normal_deviation_weight = 1.0; c.roundness_weight = 0.05; c.straightness_weight = 3; c.normal_seam_weight = 1.5; c.max_cost = 9; p = xatlas.PackOptions(); p.resolution = 2048; p.padding = 6; p.bilinear = True; p.bruteForce = False
at.generate(chart_options=c, pack_options=p); m, idx, uv = at[0]; print("pieces", at.chart_count, "sheets", at.atlas_count, "used", round(at.utilization, 3), "size", at.width, at.height, "points", len(m))
np.savez(f"{W}/unfolded.npz", P=P[m], I=idx, U=uv.astype("f4"), M=m)
