"""Measure every frame between title cues. No solutions or input labels."""

import sys, json, cv2 as cv, numpy as np, multiprocessing as mp
from pathlib import Path

cv.setNumThreads(1)


def track(pair):
    a, b = pair
    v = cv.VideoCapture(sys.argv[1])
    start = round(30 * a["titleSeconds"])
    end = round(30 * b["titleSeconds"])
    v.set(cv.CAP_PROP_POS_FRAMES, start)
    traces = []
    prev = None
    for frame in range(start, end):
        ok, im = v.read()
        if not ok:
            raise RuntimeError(frame)
        small = cv.resize(im, (320, 180), interpolation=cv.INTER_AREA)
        gray = cv.cvtColor(small, cv.COLOR_BGR2GRAY)
        masks = [
            cv.inRange(cv.cvtColor(small, cv.COLOR_BGR2HSV), lo, hi)
            for lo, hi in [
                ((0, 110, 74), (10, 255, 255)),
                ((13, 175, 180), (32, 255, 255)),
                ((88, 35, 80), (125, 255, 245)),
            ]
        ]
        blobs = []
        for mask in masks:
            n, _, stats, centres = cv.connectedComponentsWithStats(mask)
            blobs.append(
                [
                    list(map(int, stats[i]))
                    for i in (1 + stats[1:, 4].argsort()[::-1][:6])
                    if stats[i, 4] > 5
                ]
            )
        dx = dy = change = 0
        moving = []
        if prev is not None:
            change = cv.absdiff(gray, prev).mean()
            points = cv.goodFeaturesToTrack(prev, 100, 0.015, 6)
            if points is not None:
                q, status, err = cv.calcOpticalFlowPyrLK(
                    prev, gray, points, None, winSize=(13, 13), maxLevel=2
                )
                valid = ((status > 0) & (err < 22)).ravel()
                if valid.sum() > 5:
                    flow = (q - points)[valid, 0, :]
                    dx, dy = np.median(flow, axis=0)
                    residual = flow - [dx, dy]
                    ids = np.where(np.linalg.norm(residual, axis=1) > 1.2)[0]
                    if len(ids):
                        moving = np.round(
                            np.column_stack([points[valid, 0, :][ids], residual[ids]]),
                            1,
                        ).tolist()
        traces.append(
            [
                frame,
                round(float(dx), 2),
                round(float(dy), 2),
                round(float(change), 2),
                *blobs,
                moving,
            ]
        )
        prev = gray
    np.savez_compressed(
        Path(sys.argv[2]) / str(a["order"]),
        data=np.frombuffer(
            json.dumps(traces, separators=(",", ":")).encode(), np.uint8
        ),
    )
    print(a["order"], len(traces), flush=True)


if __name__ == "__main__":
    index = json.load(
        open(Path(__file__).resolve().parents[1] / "reference/index.json")
    )[16:] + [{"titleSeconds": 3371.0}]
    jobs = list(zip(index, index[1:]))
    jobs.sort(key=lambda k: k[0]["order"] not in [20, 60, 61, 62, 63, 64, 65, 86])
    with mp.Pool(5) as pool:
        pool.map(track, jobs, chunksize=1)
