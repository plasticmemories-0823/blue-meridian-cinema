"""Rebuild the camera path for frames 969–1584 of Blue Meridian.

Only *height* is constrained by the moving parts as they open. Lateral placement,
focal length, roll and azimuth are drawn independently of the hinges. No aiming
correction is applied to the camera from a part at render time.
"""

import argparse
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "src"
OUTPUT = ROOT / "check" / "camera"
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

F = np.arange(969, 1585, dtype="d")


def read(f):
    return json.loads(Path(f).read_text("utf8"))


def write(path, data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if path.resolve().parent != OUTPUT.resolve() or SOURCE.resolve() == OUTPUT.resolve():
        raise ValueError("Camera output must be independent of the source data.")
    temp = path.with_suffix(".json.tmp")
    with temp.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text + "\n")
    temp.replace(path)


def saturate(x):
    return np.clip(x, 0.0, 1.0)


def ramp(a, b):
    u = saturate((F - a) / (b - a))
    return u**3 * (10 + u * (-15 + 6 * u))


def filt(x, r=3):
    return gaussian_filter1d(np.asarray(x), r, axis=0, mode="nearest")


def curve(rows, sig=3, method=CubicSpline):
    q = np.array(rows, dtype="d")
    y = method(q[:, 0], q[:, 1:], axis=0)(np.clip(F, q[0, 0], q[-1, 0]))
    return filt(y, sig) if sig else y


def expand(source):
    x = sorted(map(int, source.keys()))
    keys = list(source[str(x[0])])
    m = PchipInterpolator(x, np.asarray([[source[str(i)][k] for k in keys] for i in x]), axis=0)(np.clip(F, 969, 1580))
    return {k: m[:, j, :] for j, k in enumerate(keys)}


def at(f):
    return f - 969


def array(a):
    return np.array(a, dtype="d")


def mix(a, b, u):
    while u.ndim < a.ndim:
        u = u[..., None]
    return a + u * (b - a)


def rot(az, el, bank):
    a, b, c = np.deg2rad([az, el, bank])
    ca = np.cos(a)
    sa = np.sin(a)
    cb = np.cos(b)
    sb = np.sin(b)
    axis = np.column_stack((sa * cb, -ca * cb, sb))
    xx = np.column_stack((ca, sa, np.zeros_like(ca)))
    yy = np.column_stack((-sa * sb, ca * sb, cb))
    co = np.cos(c)[:, None]
    si = np.sin(c)[:, None]
    return np.stack((xx * co + yy * si, yy * co - xx * si, axis), axis=2)


def rdot(a, b):
    return np.einsum("ij,ij->i", a, b)


# All times are 24 fps print exposures. The register between the two stages
# is inherited from the negative at f969. No cut until the reveal is over.
CUTS = (1201, 1264, 1336, 1408, 1498)
LANDS = [
    (977, "eye"),
    (982, "eye"),
    (992, "eye"),
    (1009, "eye"),
    (1020, "eye"),
    (1025, "eye"),
    (1034, "eye"),
    (1038, "eye"),
    (1048, "pauldronR"),
    (1054, "chestR"),
    (1060, "chest"),
    (1064, "chestL"),
    (1072, "abdomen"),
    (1083, "waist"),
    (1087, "hipL"),
    (1092, "thighL"),
    (1098, "kneeUpperL"),
    (1101, "patellaL"),
    (1105, "kneeLowerL"),
    (1109, "shinL"),
    (1116, "cuffL"),
    (1122, "instepL"),
    (1126, "tipL"),
]


def pos(a, ref):
    if isinstance(ref, str):
        return a[ref]
    if isinstance(ref, dict):
        return sum(v * a[k] for k, v in ref.items())
    return np.broadcast_to(np.array(ref, "d"), (len(F), 3))


def star(a, t, ref):
    return pos(a, ref)[at(t)]


def world_to_angle(c):
    return np.rad2deg([np.arctan2(c[0, 2], -c[1, 2]), np.arcsin(c[2, 2]), np.arctan2(c[2, 0], c[2, 1])])


def vector(a):
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1.0e-10)


def raw(block, sig=1.0, method=PchipInterpolator):
    seq = curve(block, 0, method)
    return filt(seq, sig) if sig else seq


def key(a, block, sig):
    # f, target, normalized x/y, visible height at target, focal length, yaw, elevation,
    # roll, focus offset, f-stop. Smooth the world aim independently of the lens.
    rows = []
    for f, ref, x, y, h, mm, az, el, bank, fd, iris in block:
        r = rot(*[np.array([v]) for v in (az, el, bank)])[0]
        p = star(a, f, ref) + r[:, 0] * (0.5 - x) * 2.2 * h + r[:, 1] * (y - 0.5) * h
        rows.append((f, *p, h, mm, az, el, bank, fd, iris))
    return raw(rows, sig)


def lay(seq, blur=0.45):
    aim = seq[:, :3]
    h, mm, az, el, bank, fd, iris = seq[:, 3:].T
    dist = h * mm / 36.0
    camera = aim + rot(az, el, bank)[:, :, 2] * dist[:, None]
    b = np.column_stack((camera, az, el, bank, mm, dist + fd, iris))
    return filt(b, blur) if blur else b


def previous():
    # These thirteen original camera samples continue the incoming pursuit.
    # Only the early part of this curve is used in the 970–977 crossfade.
    bridge = read(HERE / "handoff.json")
    known = []
    for i in range(969, 982):
        m = bridge[str(i)]
        mat = array(m["camera"])
        known.append([i, *mat[:3, 3], *world_to_angle(mat), m["lens"], m["focus"], m["iris"]])
    return raw(known, 0)


def wind(a):
    # The shoulder line takes the weight first. Fix the sight line through the
    # resisted lift so that the small facial rebound plays within a steady frame.
    lead = key(
        a,
        [
            (969, "eye", 0.385, 0.37, 458, 50.72, 7.28, -8.48, -1.95, 0, 0.01292),
            (971, "eye", 0.419, 0.34, 417, 52.4, 8.82, -8.68, -1.19, 1, 0.0143),
            (973, "eye", 0.465, 0.343, 317, 58.25, 9.18, -8.1, -0.46, 3, 0.017),
            (975, "eye", 0.493, 0.414, 202, 64.8, 7.7, -6.9, 0.23, 2, 0.020),
            (978, "eye", 0.508, 0.421, 114, 76.0, 3.8, -12.3, 0.62, 0, 0.027),
            (981, "eye", 0.508, 0.708, 91, 82, 1.5, -21.7, 0.45, -0.35, 0.032),
            (985, "eye", 0.507, 0.707, 86, 84, 0.7, -29.75, 0.12, -0.3, 0.033),
            (992, "eye", 0.505, 0.716, 83, 84, -0.25, -33.3, -0.25, -0.2, 0.033),
            (1003, "eye", 0.497, 0.674, 80, 87, -1.1, -34.55, -0.44, 0, 0.034),
            (1013, "eye", 0.498, 0.667, 77, 87, -1.3, -35.95, -0.43, 0.1, 0.034),
            (1020, "eye", 0.497, 0.711, 76, 86, -1.3, -32.1, -0.31, 0, 0.033),
            (1025, "eye", 0.499, 0.514, 80, 82, -1.9, -17.7, -0.5, 0, 0.033),
            (1029, "eye", 0.505, 0.505, 86, 78.0, -3.3, -10.5, -0.95, 0, 0.032),
            (1033, "eye", 0.505, 0.469, 91, 76.0, -5.8, -8.3, -1.5, 0, 0.031),
            (1038, "eye", 0.508, 0.417, 99, 70.0, -10.0, -10.9, -2.7, -0.1, 0.030),
            (1042, "eye", 0.52, 0.301, 112, 63.0, -14.0, -13.6, -4.3, -1.0, 0.028),
            (1048, "eye", 0.577, 0.15, 132, 57.0, -19.0, -19.0, -5.5, -7.0, 0.022),
            (1052, "eye", 0.602, 0.068, 133, 57.0, -19.0, -21.0, -5.2, -8.0, 0.021),
        ],
        1.02,
    )
    head = lay(lead, 0.54)
    return mix(previous(), head, ramp(970, 977))


def descent(a):
    # Draw a single lateral sweep. The crossing times constrain the height of
    # the lit surface alone. Lens and orbit never inherit a panel's local roll.
    path = raw(
        [
            (1033, -1, -28, 90, 74.0, -6.0, -8.0, -1.0, 0, 0.031),
            (1039, 1, -30, 101, 69.0, -11.0, -11.6, -3.0, 0, 0.029),
            (1044, -17, -20, 120, 60.0, -18.0, -15.5, -5.0, 0, 0.024),
            (1049, -42, -13, 132, 55.0, -23.7, -20.0, -6.2, 0, 0.022),
            (1054, -40, -24, 120, 55.0, -24.0, -22.0, -5.0, 0, 0.021),
            (1060, -13, -37, 108, 58.0, -14.0, -25.0, -2.1, 0, 0.02),
            (1066, 10, -46, 99, 61.0, -1.6, -26.0, 1.6, 0, 0.019),
            (1073, 15, -48, 97, 62.0, 10.0, -27.0, 3.6, 0, 0.019),
            (1081, 9, -53, 104, 60.0, 18.2, -25.0, 3.0, 0, 0.018),
            (1087, 25, -53, 111, 57.0, 23.0, -22.4, 0.4, 0, 0.018),
            (1093, 56, -66, 115, 55.0, 28.0, -21.0, -2.7, 0, 0.017),
            (1100, 88, -91, 109, 54.0, 33.0, -22.5, -5.4, 0, 0.016),
            (1109, 108, -92, 114, 54.0, 37.0, -26.0, -2.0, 0, 0.016),
            (1116, 110, -83, 127, 51.0, 33.0, -29.0, 2.7, 0, 0.015),
            (1121, 113, -82, 151, 47.0, 24.0, -34.0, 3.5, 0, 0.014),
            (1126, 99, -80, 197, 41.0, 14.0, -42.0, 1.9, 0, 0.012),
            (1131, 74, -54, 262, 35.0, 3.0, -53.0, -1.6, 0, 0.011),
            (1137, 28, -24, 372, 30.0, -8.0, -63.0, -6.0, 0, 0.009),
        ],
        1.95,
        CubicSpline,
    )
    x, y, h, mm, az, el, roll, off, iris = path.T
    U = rot(az, el, roll)[:, :, 1]
    lift = []
    for i, name in LANDS[6:]:
        j = at(i)
        p = star(a, i, name)
        dx, dy = p[0] - x[j], p[1] - y[j]
        offset = {1034: 0, 1038: -5, 1048: 1.5, 1054: 3.0, 1064: -2.0, 1087: 0.0, 1122: -11.0, 1126: -20.0}.get(i, 0.0)
        z = p[2] + (dx * U[j, 0] + dy * U[j, 1] + offset) / U[j, 2]
        lift.append((i, z))
    z = raw(lift, 2.2)[:, 0]
    seq = np.column_stack((x, y, z, h, mm, az, el, roll, off, iris))
    # Smooth AF from the visor to the seams on the near leg.
    ray = rot(az, el, roll)[:, :, 2]
    seq[:, 8] = raw([(i, -np.dot(star(a, i, n) - seq[at(i), :3], ray[at(i)])) for i, n in LANDS[6:]], 2.7)[:, 0]
    rail = lay(seq, 1.41)
    # Small reduction of vertical acceleration when crossing the raised skirt.
    w = ramp(1073.0, 1082.0) * (1.0 - ramp(1086.0, 1094.0))
    rail[:, 2] += w * (filt(rail[:, 2], 3.32) - rail[:, 2])
    return rail


def reveal(a):
    # Chambered foot thrust into an under-slung crane. Do not follow the wings
    # sideways when they open inside the widening frame.
    e = key(
        a,
        [
            (1118, "cuffL", 0.546, 0.54, 134, 49.0, 30.0, -31.0, 3.1, 0, 0.014),
            (1124, "instepL", 0.613, 0.447, 175, 43.0, 17.0, -37.0, 2.5, -5, 0.016),
            (1128, "tipL", 0.698, 0.452, 233, 39.5, 8.0, -43.0, 0.55, -12, 0.019),
            (1133, {"toeL": 0.48, "toeR": 0.38, "belt": 0.14}, 0.543, 0.545, 326, 36.0, 2.0, -41.0, -1.8, -18, 0.021),
            (1138, {"toeL": 0.28, "toeR": 0.28, "belt": 0.44}, 0.498, 0.528, 431, 34.0, -2.0, -37.5, -3.1, 3, 0.019),
            (
                1146,
                {"toeL": 0.17, "toeR": 0.17, "belt": 0.49, "core": 0.17},
                0.487,
                0.532,
                623,
                35.0,
                -5.0,
                -35.0,
                -5.0,
                15,
                0.014,
            ),
            (1156, {"belt": 0.85, "core": 0.15}, 0.493, 0.479, 825, 37.0, 1.0, -25.0, -5.0, 12, 0.011),
            (1166, {"belt": 0.89, "core": 0.11}, 0.499, 0.454, 873, 40.0, 12.0, -18.0, -3.0, 8, 0.011),
            (1184, {"belt": 0.92, "core": 0.08}, 0.528, 0.451, 858, 45.0, 32.0, -9.0, 1.0, 10, 0.011),
            (1205, {"belt": 0.89, "core": 0.11}, 0.546, 0.449, 789, 48.0, 46.0, -7.0, 4.0, 9, 0.011),
        ],
        2.45,
    )
    return lay(e, 1.3)


def first(a):
    t = mix(wind(a), descent(a), ramp(1036, 1047))
    return mix(t, reveal(a), ramp(1118, 1132))


def tail(a):
    # Travel with a signal down the banked tail. The end piece rides through
    # the narrow focal plane first, the second chain lags nine exposures.
    rows = []
    for j in range(9):
        f = 1203 + 5 * j
        u = j / 8.0
        rows.append(
            (
                f,
                "tailL" + str(j),
                0.61 - 0.191 * u,
                0.446 + 0.131 * u,
                128.0 - 29.0 * np.sin(np.pi * u) + 43.0 * u,
                62.0 - 17.0 * u,
                99.0 + 60.0 * u,
                6 + 22.0 * u,
                -13.0 + 22.0 * u,
                -5,
                0.019 - 0.004 * u,
            )
        )
    rows.extend(
        [
            (1249, "tailL8", 0.426, 0.541, 221, 42, 164, 32, 12.0, -6, 0.014),
            (1256, "tailL8", 0.413, 0.489, 286, 40, 174, 36, 13.5, -3, 0.013),
            (1267, "tailL8", 0.389, 0.475, 373, 41, 188, 38, 10.0, 18, 0.012),
        ]
    )
    seq = key(a, rows, 2.9)
    lead = np.minimum(F - 1203, 0)
    seq[:, :3] += lead[:, None] * (seq[at(1209), :3] - seq[at(1204), :3]) * 0.2
    return lay(seq, 1.4)


def hand(a):
    return lay(
        key(
            a,
            [
                (1260, "palmL", 0.65, 0.563, 105, 56.0, -26.0, -8.0, 13.0, -5, 0.023),
                (1267, "palmL", 0.62, 0.51, 93, 60.0, -31.0, -12.0, 11.0, -7, 0.024),
                (1277, "palmL", 0.572, 0.47, 73, 65.0, -39.0, -18.0, 7.0, -5, 0.028),
                (1287, "palmL", 0.563, 0.421, 68, 69.0, -47.0, -21.0, 0.5, -10, 0.029),
                (1299, "palmL", 0.567, 0.408, 63, 72.0, -53.0, -23.0, -4.0, -16, 0.029),
                (1312, "palmL", 0.584, 0.424, 61, 72.0, -56.0, -26.6, -8.0, -15, 0.028),
                (1320, "palmL", 0.551, 0.474, 68, 68.0, -55.0, -29.0, -8.5, -11, 0.026),
                (1326, "palmL", 0.54, 0.53, 89, 62.0, -49.0, -28.0, -6.0, -6, 0.023),
                (1338, "palmL", 0.444, 0.606, 160, 52.0, -28.0, -20.0, 1.0, -2, 0.02),
            ],
            2.36,
        ),
        0.83,
    )


def wings(a):
    both = {"wingRootL": 0.48, "wingRootR": 0.42, "belt": 0.10}
    back = {"wingRootL": 0.35, "wingRootR": 0.35, "belt": 0.3}
    return lay(
        key(
            a,
            [
                (1332, "wingOuterL", 0.408, 0.416, 168, 56.0, 120, 5, -14, -5, 0.022),
                (1341, "wingRootL", 0.476, 0.39, 199, 58.0, 137, 10, -13, -7, 0.02),
                (1351, "wingRootL", 0.435, 0.329, 273, 55.0, 151, 15, -9, -12, 0.018),
                (1366, both, 0.491, 0.352, 381, 48.0, 178, 18, -2, -21, 0.014),
                (1379, back, 0.503, 0.322, 509, 44.0, 209, 8.0, 7.0, -35, 0.012),
                (1390, back, 0.56, 0.34, 599, 42.0, 224, -6.0, 10.0, -26, 0.011),
                (1412, back, 0.602, 0.359, 684, 43.0, 243, -17.0, 8.0, -10, 0.01),
            ],
            3.0,
        ),
        1.25,
    )


def silence(a):
    long = {"eye": 0.21, "core": 0.17, "belt": 0.62}
    return lay(
        key(
            a,
            [
                (1402, long, 0.575, 0.428, 934, 51.0, 61.0, -22.0, 8.0, 22, 0.008),
                (1419, long, 0.54, 0.431, 884, 55.0, 54.0, -18.0, 6.0, 18, 0.009),
                (1443, long, 0.492, 0.431, 842, 59.0, 37.0, -13.0, 2.0, 11, 0.01),
                (1466, long, 0.466, 0.464, 707, 61.0, 16.0, -11.0, -1.2, 10, 0.011),
                (1480, {"eye": 0.22, "core": 0.33, "belt": 0.45}, 0.449, 0.546, 551, 62.0, 3.0, -10.0, -3.0, 0, 0.012),
                (
                    1493,
                    {"eye": 0.32, "core": 0.51, "belt": 0.17},
                    0.432,
                    0.554,
                    389,
                    64.0,
                    -11.0,
                    -9.0,
                    -5.0,
                    -8,
                    0.014,
                ),
                (1502, {"eye": 0.45, "core": 0.55}, 0.418, 0.558, 283, 67.0, -19.0, -8.0, -6.0, -7, 0.016),
            ],
            3.5,
        ),
        1.2,
    )


def gesture(a):
    g = lay(
        key(
            a,
            [
                (1497, "eye", 0.626, 0.686, 54.0, 86.0, -24.0, -7.0, 31.0, -1, 0.035),
                (1500, "eye", 0.604, 0.634, 59.0, 83.0, -21.0, -9.0, 29.0, -1, 0.034),
                (1503, "eye", 0.579, 0.513, 77.0, 79.0, -13.0, -11.0, 24.0, 0, 0.043),
                (1506, "eye", 0.596, 0.44, 98.0, 78.0, 1.0, -12.0, 21.0, 0, 0.051),
                (1508, "eye", 0.617, 0.39, 116.0, 80.0, 9.0, -14.0, 19.0, -2, 0.063),
                (1510, "eye", 0.64, 0.37, 132.0, 83.0, 14.0, -16.0, 18.0, -23, 0.079),
                (1512, "eye", 0.657, 0.38, 152.0, 72.0, 10.0, -16.0, 15.0, -98, 0.072),
                (1514, "eye", 0.68, 0.414, 165.0, 65.0, 1.0, -18.0, 12.0, -131, 0.048),
                (1516, "eye", 0.705, 0.545, 174.0, 55.0, -6.0, -20.0, 9.0, -97, 0.036),
                (1518, "eye", 0.754, 0.69, 184.0, 53.0, -6.0, -24.0, 3.0, -54, 0.034),
                (1520, "eye", 0.77, 0.774, 186.0, 54.0, -2.0, -24.0, -2.0, -26, 0.032),
                (1523, "eye", 0.778, 0.787, 189.0, 54.0, 2.0, -22.0, -7.0, -4, 0.026),
                (1526, "eye", 0.78, 0.798, 192.0, 57.0, 4.0, -20.0, -10.0, 4, 0.023),
                (1529, "eye", 0.781, 0.8, 187.0, 62.0, 6.0, -19.0, -10.0, -5, 0.024),
                (1532, "eye", 0.773, 0.79, 178.0, 67.0, 8.0, -19.0, -7.0, -23, 0.031),
                (1534, "eye", 0.761, 0.753, 166.0, 71.0, 8.0, -17.0, -3.0, -58, 0.046),
                (1536, "eye", 0.74, 0.69, 174.0, 79.0, 6.0, -13.0, 3.0, -101, 0.076),
                (1537, "eye", 0.737, 0.64, 171.0, 86.0, 0.0, -11.0, 6.0, -147, 0.094),
                (1538, "eye", 0.726, 0.561, 171.0, 94.0, -7.0, -10.0, 10.0, -203, 0.135),
                (1539, "eye", 0.644, 0.447, 180.0, 111.0, -16.0, -9.0, 11.0, -215, 0.186),
                (1540, "eye", 0.58, 0.403, 184.0, 127.0, -22.0, -8.5, 10.0, -198, 0.226),
                (1541, "eye", 0.538, 0.382, 184.0, 130.0, -25.0, -8.4, 10.0, -176, 0.255),
                (1542, "eye", 0.51, 0.369, 183.0, 132.0, -25.2, -8.36, 9.5, -164, 0.273),
                (1544, "eye", 0.499, 0.351, 179.0, 134.0, -25.5, -8.12, 9.7, -149, 0.286),
                (1547, "eye", 0.502, 0.367, 181.0, 134.0, -25.23, -8.27, 9.8, -162, 0.294),
                (1556, "eye", 0.489, 0.37, 173.0, 137.0, -25.25, -8.59, 9.72, -186, 0.31),
            ],
            0.625,
        ),
        0.39,
    )
    return send(a, g)


def send(a, g):
    # One physical carriage. Travel strictly parallel to the emitter using
    # integrated velocity. The existing 98-unit parallax offset lets the beam
    # streak past the right edge of the film as the camera runs beside it.
    def run(t0, duration):
        t = F - t0
        v = np.clip(t / duration, 0.0, 1.0)
        return duration * v**4 * (2.5 + v * (-3.0 + v)) + np.maximum(t - duration, 0.0)

    # The negative has no edit or discontinuity at F1556. The carriage takes
    # up the last close-up drift and accelerates with the light at F1558.
    origin = 1555
    j0 = at(origin)
    dir0 = vector(a["aim"] - a["emit"])[at(1558)]
    leg = 553.0 * (run(1555.0, 8.0) - run(1566.0, 8.0))
    delta = np.maximum(0, F - origin)
    coast = 1.26 * (1.0 - np.exp(-delta / 1.26))
    carriage = g[j0, :3] + coast[:, None] * (g[j0, :3] - g[j0 - 1, :3]) + leg[:, None] * dir0
    # The lens holds its focal length. All change of scale comes from the
    # camera's translation. The small pan is aimed down the growing bundle.
    mm = np.full(len(F), g[j0, 6])
    iris = g[j0, 8] - (g[j0, 8] - 0.056) * ramp(1556.0, 1566.0)
    focus = g[j0, 7] + leg + coast * (g[j0, 7] - g[j0 - 1, 7])
    roll = g[j0, 5] - 0.044 * coast - 7.32 * ramp(1555.0, 1566.0)
    C = vector(a["aim"] - a["emit"])
    u0 = saturate((F - 1555.0) / 5.0)
    distance = -97.0 + 113.0 * (u0 * u0 * (3.0 - 2.0 * u0))
    seed = a["emit"] + C * distance[:, None]
    e0 = seed[j0]
    basis = rot(g[:, 3], g[:, 4], g[:, 5])
    x0, y0, z0 = (e0 - carriage[j0]) @ basis[j0]
    u0 = 0.5 - x0 * mm[j0] / (36.0 * 2.2 * z0)
    v0 = 0.5 + y0 * mm[j0] / (36.0 * z0)
    U = u0 + (0.392 - u0) * ramp(1555.0, 1563.0) + 0.027 * ramp(1564.0, 1577.0)
    V = v0 + (0.427 - v0) * ramp(1554.9, 1562.0) + 0.009 * ramp(1564.0, 1577.0)
    n = vector(carriage - seed)
    az = np.rad2deg(np.arctan2(n[:, 0], -n[:, 1]))
    el = np.rad2deg(np.arcsin(np.clip(n[:, 2], -0.99, 0.99)))
    for _ in range(9):
        basis = rot(az, el, roll)
        front = rdot(n, basis[:, :, 2])
        dx = (0.5 - U) * 36.0 * 2.2 / mm * front - rdot(n, basis[:, :, 0])
        dy = (V - 0.5) * 36.0 / mm * front - rdot(n, basis[:, :, 1])
        dif = basis[:, :, 0] * dx[:, None] + basis[:, :, 1] * dy[:, None]
        local = rot(az, el, roll * 0)
        az -= np.rad2deg(rdot(local[:, :, 0], dif) / np.cos(np.deg2rad(el)))
        el -= np.rad2deg(rdot(local[:, :, 1], dif))
    # Take out high-frequency motion of the recoil from the camera.
    az = mix(az, filt(az, 0.92), ramp(1555.0, 1559.0))
    el = mix(el, filt(el, 0.92), ramp(1555.0, 1559.0))
    # Preserve angular momentum through the two exposures just before ignition.
    # Ease the slight backing pan as its direction settles.
    pan = raw(
        [
            (1555.0, g[j0, 3]),
            (1556.0, g[j0, 3] + 0.013),
            (1557.0, g[j0, 3] + 0.445),
            (1558.0, -23.22),
            (1559.0, -20.42),
            (1560.0, -17.83),
            (1561.0, -16.21),
            (1562.0, -15.27),
            (1563.0, -14.68),
            (1565.0, -14.0),
        ],
        0.41,
    )[:, 0]
    az = mix(pan, az, ramp(1560.0, 1564.0))
    el = mix(el, filt(el, 0.576), ramp(1555.0, 1559.0))
    rail = np.column_stack((carriage, az, el, roll, mm, focus, iris))
    rail[: j0 + 1] = g[: j0 + 1]
    return rail


def compile_rail(a, include_survey=False):
    whole = first(a)
    for cut, fn in zip(CUTS, (tail, hand, wings, silence, gesture)):
        whole[at(cut) :] = fn(a)[at(cut) :]
    camera = whole[:, :3]
    az, el, bank, mm, distance, iris = whole[:, 3:].T
    basis = rot(az, el, bank)
    rotation = Rotation.from_matrix(basis)
    qs = rotation.as_quat()[:, [3, 0, 1, 2]]
    for j in range(1, len(F)):
        if qs[j] @ qs[j - 1] < 0:
            qs[j] *= -1.0
    angles = (rotation[1:] * rotation[:-1].inv()).as_rotvec(degrees=True)
    data = np.column_stack((camera, qs, mm, distance, iris))
    if not (np.isfinite(data).all() and min(mm) > 20 and min(distance) > 40 and min(iris) > 0.003):
        raise ValueError("Invalid camera track. Check the lens, focus distance and aperture.")
    sample = {}

    def screen(i, name):
        j = at(i)
        x, y, d = (a[name][j] - camera[j]) @ basis[j]
        xx = 0.5 - x * mm[j] / (36.0 * 2.2 * d)
        yy = 0.5 + y * mm[j] / (36.0 * d)
        return [name, xx, yy, el[j], -d * 36 / mm[j], -d - distance[j]]

    for i, name in LANDS + [
        (1140, "eye"),
        (1156, "eye"),
        (1204, "tailL0"),
        (1243, "tailL8"),
        (1284, "palmL"),
        (1302, "palmL"),
        (1351, "wingRootL"),
        (1443, "eye"),
        (1502, "eye"),
        (1516, "fistR"),
        (1526, "fistR"),
        (1543, "eye"),
        (1543, "emit"),
        (1556, "eye"),
        (1556, "emit"),
        (1577, "eye"),
    ]:
        out = screen(i, name)
        _, x, y, angle, span, focus = out
        print(f"{i:4d}  {name:<14} {x:.3f},{y:.3f}   elevation {angle:.1f}   span {span:.1f}   focus {focus:.1f}")
        sample[str(i) + "." + name] = out
    for lo, hi in [
        (969, 981),
        (982, 1020),
        (1021, 1044),
        (1045, 1123),
        (1124, 1155),
        (1156, 1200),
        (1201, 1263),
        (1264, 1335),
        (1336, 1407),
        (1408, 1497),
        (1498, 1553),
        (1554, 1566),
        (1567, 1580),
    ]:
        seg = slice(at(lo), at(hi))
        val = np.linalg.norm(angles[seg], axis=1)
        dd = np.linalg.norm(np.diff(camera[seg], axis=0), axis=1)
        acc = np.linalg.norm(np.diff(angles[seg], axis=0), axis=1)
        print(
            "Motion",
            lo,
            hi,
            "step",
            round(float(max(val)), 3),
            lo + np.argmax(val),
            "dv",
            round(float(max(acc)), 3),
            "travel",
            round(float(max(dd)), 2),
        )
    survey = {str(i): {k: screen(i, k)[1:] for k in a} for i in range(969, 1581)} if include_survey else None
    return {str(i): data[at(i)].tolist() for i in range(969, 1585)}, sample, survey


def main():
    parser = argparse.ArgumentParser(description="Rebuild the orbit camera from 3D marker tracks.")
    parser.add_argument("--verify", action="store_true", help="Compare with src/shotrail.json after compilation")
    parser.add_argument(
        "--survey", action="store_true", help="Also project every tracked 3D point to check/camera/screenmap.json"
    )
    args = parser.parse_args()
    markers = read(SOURCE / "marks3d.json")
    surfaces = read(SOURCE / "surface.json")
    for data in (markers, surfaces):
        if set(data) != {str(i) for i in range(969, 1581)}:
            raise ValueError("Expected complete marker tracks from frame 969 through 1580.")
    rail, sample, survey = compile_rail(expand(markers) | expand(surfaces), args.survey)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write(OUTPUT / "shotrail.json", rail)
    write(OUTPUT / "landmarks.json", sample)
    if args.survey:
        write(OUTPUT / "screenmap.json", survey)
    print(f"Generated {len(rail)} camera samples in check/camera/")
    if args.verify:
        # Keep the production data out of the solve. A changed shot remains inspectable.
        reference = read(SOURCE / "shotrail.json")
        if set(rail) != set(reference):
            raise ValueError("Reference frame numbers differ.")
        actual = np.array(list(rail.values()), dtype=float)
        baseline = np.array([reference[i] for i in rail], dtype=float)
        if actual.shape != (616, 10) or baseline.shape != actual.shape:
            raise ValueError("Expected 616 camera samples with ten values each.")
        diff = np.abs(actual - baseline)
        print(f"Compared {diff.size} values. Maximum absolute difference: {diff.max():.12g}")
        if not np.all(diff <= 1e-8):
            row, column = np.unravel_index(np.argmax(diff), diff.shape)
            raise SystemExit(f"Camera differs at frame {row + 969}, zero-based column {column}.")
        print("Camera agrees with the reference to 1e-8.")


if __name__ == "__main__":
    main()
