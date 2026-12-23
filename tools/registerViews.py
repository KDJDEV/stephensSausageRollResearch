"""Reproduce the local registration and grid previews used for layout review.

Use the original movie. See docs/fullRuns.md for calibration, drift and sampling.
The output grid is approximate and has no access to puzzle coordinates or depth.
"""

import argparse
from pathlib import Path
import csv
import cv2 as c
import numpy as np

c.setNumThreads(1)


# world pixels under simple pinhole model
def fromScreen(p):
    return (p - [319.5, 179.5]) / (1 + (p[:, 1:2] - 179.5) / 420) / [28.8, 23.04]


def reg(n, movie, folder, i0, i1):
    v = c.VideoCapture(movie)
    if (
        not v.isOpened()
        or abs(v.get(c.CAP_PROP_FPS) - 30) > 0.001
        or (v.get(3), v.get(4)) != (640, 360)
    ):
        raise ValueError(
            "The camera and frame index are calibrated to the 640x360, 30 fps source movie."
        )
    v.set(1, i0)

    def measure(g, h, p):
        if p is None or len(p) < 5:
            return np.zeros(3), 0
        q, s, e = c.calcOpticalFlowPyrLK(g, h, p, None, winSize=(19, 19), maxLevel=3)
        good = (s.ravel() > 0) & (e.ravel() < 24)
        a = fromScreen(p.reshape(-1, 2)[good])
        b = fromScreen(q.reshape(-1, 2)[good])
        if len(a) < 4:
            return np.zeros(3), 0
        d = a - b
        diff = d - np.median(d, 0)
        wt = 1 / (1 + np.sum(diff**2, 1) / 0.006)
        x = np.sum(a * wt[:, None], 0) / wt.sum()
        dd = np.sum(d * wt[:, None], 0) / wt.sum()
        scale = np.sum((a - x) * (d - dd) * wt[:, None]) / (
            np.sum((a - x) ** 2 * wt[:, None]) + 3
        )
        return np.r_[dd - scale * x, scale], int(wt.sum())

    last = None
    poses = []
    recent = []
    allframes = []
    for i in range(i0, i1 + 1):
        ok, im = v.read()
        assert ok
        g = c.cvtColor(im, c.COLOR_BGR2GRAY)
        if last is None:
            last = g
        delta = c.absdiff(g, last)
        allframes.append([i, delta.mean(), c.countNonZero(delta)])
        last = g
        if (i - i0) % 5 != 0:
            continue
        p = c.goodFeaturesToTrack(g, 265, 0.011, 8, blockSize=5)
        if p is not None:
            p = p.reshape(-1, 2)
            p = p[(np.abs(p[:, 0] - 320) > 48) | (np.abs(p[:, 1] - 180) > 54)]
        if not recent:
            z = np.zeros(3)
            cnt = 0
        else:
            pre, points, orig = recent[-1]
            d, cnt = measure(pre, g, points)
            if len(recent) > 1 and np.linalg.norm(d[:2]) < 1.2:
                pre2, points2, orig2 = recent[-2]
                d2, cnt2 = measure(pre2, g, points2)
                if (
                    cnt2 > 0.5 * cnt
                    and np.linalg.norm((orig2 + d2 - orig - d)[:2]) < 0.23
                ):
                    d = 0.7 * (orig2 + d2 - orig) + 0.3 * d
            z = orig + d
        recent = (recent + [(g, p, z)])[-2:]
        poses.append([i, *z, cnt])
    v.release()
    np.savez_compressed(folder / f"{n}.npz", poses=poses, frames=allframes)
    print(n, round(i0 / 30, 2), round(i1 / 30, 2), np.round(z, 2), flush=True)


def project(s=29.8, y=0.48, scale=1):
    # center player toes
    return (
        np.array(
            [
                [s, -319.5 * s * 0.8 / 420, 319.5],
                [0, s * 0.8 * (1 - 179.5 / 420), 179.5],
                [0, -s * 0.8 / 420, 1.0],
            ]
        )
        @ np.array([[1.0, 0, 0], [0, 1, y], [0, 0, 1]])
        @ np.diag([scale, scale, 1])
    )


def tx(x, y):
    return np.array([[1.0, 0, x], [0, 1, y], [0, 0, 1]])


def show(a, x, y, k=23, g=1):
    a = a.copy()
    if g:
        a[::k, :] = a[::k, :] // 2 + [65, 65, 8]
        a[:, ::k] = a[:, ::k] // 2 + [65, 65, 8]
        for i in range(a.shape[1] // k):
            for v in [11, a.shape[0] - 4]:
                c.putText(
                    a,
                    str(i - x),
                    (i * k + 1, v),
                    0,
                    0.34,
                    (255, 255, 255),
                    1,
                    c.LINE_AA,
                )
        for i in range(a.shape[0] // k):
            for u in [0, a.shape[1] - k]:
                c.putText(
                    a,
                    str(i - y),
                    (u, i * k + k // 2 + 3),
                    0,
                    0.34,
                    (255, 255, 255),
                    1,
                    c.LINE_AA,
                )
        c.circle(a, (int((x + 0.5) * k), int((y + 0.5) * k)), 6, (0, 255, 255), 1)
    return a


def atlas(n, movie, folder):
    poses = np.load(folder / f"{n}.npz")["poses"]
    pos = poses[:, 1:4].copy()
    pos -= pos[3]
    pos[:, :2] = np.cumsum(
        np.diff(pos[:, :2], axis=0, prepend=pos[0:1, :2]) * np.exp(pos[:, 2:3]) * 0.962,
        axis=0,
    )
    # correct small loop errors
    if np.linalg.norm(pos[-1, :2]) < 2.7:
        pos -= np.linspace(0, 1, len(pos))[:, None] * pos[-1]
    k = 22
    X, Y = np.maximum(7, np.ceil(5 - pos[:, :2].min(0)).astype(int))
    W, H = np.maximum(7, np.ceil(5 + pos[:, :2].max(0)).astype(int)) + [X, Y] + 1
    # Reserve extra space to show the perimeter around The Great Tower.
    if n == 20:
        Y = 14
        X = 14
        W = 24
        H = 24
    start = np.diag([k, k, 1]) @ tx(X + 0.5, Y + 0.5)
    v = c.VideoCapture(movie)
    v.set(1, int(poses[0, 0]))
    imgs = []
    times = []
    orig = []
    for j, ((f, *_), p) in enumerate(zip(poses, pos)):
        ok, a = v.read()
        assert ok
        if j in [0, 3, 5, 7] or j % 5 == 0 or j == len(pos) - 2:
            h = (
                start
                @ tx(p[0], p[1])
                @ np.diag([np.exp(p[2]), np.exp(p[2]), 1])
                @ np.linalg.inv(project())
            )
            m = c.warpPerspective(a, h, (W * k, H * k))
            imgs.append(m)
            times.append(f / 30)
            if j in [0, 3, 5, 7]:
                orig.append(m)
        for _ in range(4):
            v.grab()
    v.release()
    a = np.array(imgs)
    grey = np.all(a == 0, 3)
    # robust median in small blocks
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med = np.vstack(
            [
                np.nanmedian(
                    np.where(
                        grey[:, i : i + 50, :, None],
                        np.nan,
                        a[:, i : i + 50].astype("f"),
                    ),
                    axis=0,
                )
                for i in range(0, H * k, 50)
            ]
        ).astype("uint8")
    c.imwrite(str(folder / f"{n}m.jpg"), show(med, X, Y, k), [1, 96])
    c.imwrite(str(folder / f"{n}a.jpg"), show(orig[2], X, Y, k), [1, 96])
    c.imwrite(str(folder / f"{n}o.jpg"), show(orig[0], X, Y, k), [1, 96])
    # contact strip in chronological order
    sel = np.linspace(2, len(imgs) - 2, 12).round().astype(int)
    strips = []
    for j in sel:
        f = round(times[j] * 30)
        i = np.argmin(abs(poses[:, 0] - f))
        x, y = (np.round((np.array([X, Y]) + 0.5 + pos[i, :2]) * k)).astype(int)
        b = c.copyMakeBorder(imgs[j], 220, 220, 220, 220, c.BORDER_CONSTANT)[
            y + 66 : y + 374, x : x + 440
        ]
        b = c.resize(b, (202, 141), interpolation=c.INTER_AREA)
        c.putText(
            b, str(round(times[j], 1)), (1, 12), 0, 0.36, (255, 255, 255), 1, c.LINE_AA
        )
        strips.append(b)
    c.imwrite(
        str(folder / f"{n}s.jpg"),
        np.vstack([np.hstack(strips[j : j + 4]) for j in range(0, 12, 4)]),
        [1, 95],
    )
    print(n, X, Y, W, H, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie")
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "orders",
        nargs="*",
        type=int,
        help="TAS order, e.g. 20 60 84, defaults to all 70",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    audit = Path(__file__).resolve().parents[1] / "docs/audit13.csv"
    with audit.open(encoding="utf-8-sig") as f:
        rows = {int(row["order"]): row for row in csv.DictReader(f)}
    for n in args.orders or list(rows):
        if n not in rows:
            parser.error("Expected a recording order from 17 to 86")
        row = rows[n]
        reg(
            n,
            args.movie,
            args.output,
            int(row["trackStartFrame"]),
            int(row["trackEndFrame"]),
        )
        atlas(n, args.movie, args.output)


if __name__ == "__main__":
    main()
