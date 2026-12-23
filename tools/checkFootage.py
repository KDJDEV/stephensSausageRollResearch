"""Compare every bundled frame with its indexed position in a local copy of the TAS.

Run python tools/checkFootage.py movie.mp4 with NumPy and opencv-python-headless.
The luma check catches large alignment or content errors. It cannot establish a
unique frame when the scene is stationary, or validate reconstructed geometry.
"""

from pathlib import Path
import sys, json
from concurrent.futures import ThreadPoolExecutor
import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1] / "reference"
cv.setNumThreads(1)


def small(frame):
    return cv.cvtColor(
        cv.resize(frame, (80, 45), interpolation=cv.INTER_AREA), cv.COLOR_BGR2GRAY
    )


def compare(ref):
    order = ref["order"]
    video = cv.VideoCapture(sys.argv[1])
    clip = cv.VideoCapture(str(root / f"{order}.webm"))
    assert video.isOpened() and clip.isOpened()
    assert abs(video.get(cv.CAP_PROP_FPS) - 30) < 0.001
    assert abs(clip.get(cv.CAP_PROP_FPS) - 30) < 0.001
    start = round(30 * ref["clipSeconds"])
    video.set(cv.CAP_PROP_POS_FRAMES, start)
    diff = []
    for i in range(ref["frameCount"]):
        ok, source = video.read()
        valid, copy = clip.read()
        assert ok and valid, (order, i)
        diff.append(cv.absdiff(small(source), small(copy)).mean())
    assert not clip.read()[0]
    clip.release()
    video.release()
    print(
        order,
        len(diff),
        round(np.mean(diff), 3),
        round(max(diff), 3),
        start + int(np.argmax(diff)),
        flush=True,
    )
    return len(diff), sum(diff), max(diff)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        stats = list(
            pool.map(compare, json.loads((root / "index.json").read_text())[16:])
        )
    total = sum(row[0] for row in stats)
    print(
        f"{total} frames, mean absolute luma error {sum(row[1] for row in stats)/total:.3f}, maximum frame mean {max(row[2] for row in stats):.3f}"
    )
