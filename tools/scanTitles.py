"""Find candidate title intervals in a 640x360 recording. Requires FFmpeg and NumPy.

Run python tools/scanTitles.py movie.mp4 > candidates.csv and inspect the
strongest sample in each group. The detector does not identify names.
"""

import argparse, csv, sys, subprocess
import numpy as np


def scores(movie):
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-threads",
        "4",
        "-i",
        movie,
        "-vf",
        "fps=2,crop=640:76:0:272",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while data := proc.stdout.read(640 * 76):
            frame = np.frombuffer(data, np.uint8).reshape(76, 640)
            yield contrast(frame)
        if proc.wait():
            raise RuntimeError("FFmpeg could not finish decoding the recording")


def contrast(frame):
    patch = frame[26:59, 230:410]
    light = patch > 213
    return int(((patch < 45) & (np.roll(light, 3, 1) | np.roll(light, -3, 1))).sum())


def intervals(values, threshold=67):
    hits = [i for i, v in enumerate(values) if v > threshold]
    group = []
    for i in hits + [None]:
        if group and (i is None or i > group[-1] + 2):
            if len(group) >= 2:
                peak = max(group, key=values.__getitem__)
                yield group[0] * 0.5 + 0.25, group[
                    -1
                ] * 0.5 + 0.25, peak * 0.5 + 0.25, values[peak]
            group = []
        group.append(i)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie")
    parser.add_argument("--threshold", type=int, default=67)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["firstSeconds", "lastSeconds", "peakSeconds", "score"])
    writer.writerows(intervals(list(scores(args.movie)), args.threshold))
