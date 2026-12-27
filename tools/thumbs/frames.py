"""Cut the question out of each video, ready for render.js.

Usage: python3 frames.py hooks.txt cropsDir
hooks.txt lines: id|badge|Hook text. Each id is a file name in v2/gcse, v2/alevel or
v2/science, without "-music" or ".mp4".
"""
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image

V2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'v2')
# Seconds into the video where the question shows but the answer does not.
FRAME_AT = {'quiz': 2.6, 'mistake': 2.6, 'rapid': 1.8, 'tf': 2.6, 'seq': 3, 'odd': 3, 'teaser': 3}
FRAME_AT_ID = {'teaser-sequence': 1.7, 'cell-animal': 1.6, 'forces-01': 1.2, 'cell-quiz': 2.0}
# Share of the video's length, for styles where the text writes itself on.
FRAME_SHARE = {'handnote': .3, 'graph': .35}
FRAME_SHARE_ID = {'handnote-mult': .4, 'handnote-jobs': .45, 'handnote-states': .45, 'handnote-plant': .45}
# Top and bottom of the area to search, as a share of the height (skips badges and captions).
SEARCH = {'graph': (.17, .735), 'mistake': (.34, .75), 'tf': (.335, .75), 'seq': (.335, .75),
          'odd': (.35, .75), 'rapid': (.25, .75)}
KNOWN = {'cell', 'cells', 'forces', 'particles', 'alevel', 'angles', 'mean', 'pythag', 'teaser'} | set(SEARCH)


def video_path(vid):
    for folder in ('gcse', 'alevel', 'science'):
        for suffix in ('', '-music'):
            path = os.path.join(V2, folder, vid + suffix + '.mp4')
            if os.path.exists(path):
                return path
    raise FileNotFoundError(vid)


def frame(vid, kind):
    path = video_path(vid)
    share = FRAME_SHARE_ID.get(vid, FRAME_SHARE.get(kind))
    if share:
        length = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path])
        at = float(length) * share
    else:
        at = FRAME_AT_ID.get(vid, FRAME_AT.get(kind, 2.8))
    png = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', f'{at:.2f}', '-i', path, '-frames:v', '1',
                                   '-vf', 'scale=1080:1920', '-f', 'image2pipe', '-c:v', 'png', '-'])
    return Image.open(io.BytesIO(png)).convert('RGB')


def groups(rows, gap):
    return np.split(rows, np.where(np.diff(rows) > gap)[0] + 1)


def crop_note(im, a):
    white = a.min(2) > 225
    rows = groups(np.where(white[:, 700:760].mean(1) > .8)[0], 60)
    rows = max(rows, key=len)
    cols = np.where(white[rows[0]:rows[-1]].mean(0) > .5)[0]
    x0, x1, y0, y1 = cols[0] + 14, cols[-1] - 14, rows[0] + 14, rows[-1] - 44
    part = a[y0:y1, x0 + 20:x1 - 20]
    ink = np.where(((part[:, :, 0] < 110) & (part[:, :, 2] > 90)).sum(1) > 4)[0]
    bottom = max(y0 + ink[-1] + 40, y0 + int((x1 - x0) * .45))
    return im.crop((x0, y0, x1, min(bottom, y1)))


def crop_quiz(im, a):
    x0, x1, y0 = 80, 900, 424
    rows = np.where((a[y0:1500, 120:860].max(2) > 95).sum(1) > 2)[0] + y0
    parts, bottom = groups(rows, 14), rows[-1] + 50
    ring = [g for g in parts if 140 < g[-1] - g[0] < 170 and 660 < g[0] < 700]
    if not ring:
        return im.crop((x0, y0, x1, bottom))
    # Older quizzes have the timer between the question and the options: take it out.
    top_end = [g[-1] for g in parts if g[-1] < ring[0][0]][-1] + 30
    start = ring[0][-1] + 22
    out = Image.new('RGB', (x1 - x0, top_end - y0 + bottom - start))
    out.paste(im.crop((x0, y0, x1, top_end)), (0, 0))
    out.paste(im.crop((x0, start, x1, bottom)), (0, top_end - y0))
    return out


def crop_text(im, a, kind):
    height, width, _ = a.shape
    low, high = SEARCH.get(kind, (.15, .585))
    bright = a.max(2) > 95
    bright[:int(low * height)] = False
    bright[int(high * height):] = False
    rows, cols = np.where(bright.sum(1) > 2)[0], np.where(bright.sum(0) > 2)[0]
    y0, y1 = rows[0] - 45, rows[-1] + (75 if kind in ('odd', 'tf', 'seq') else 45)
    x0, x1 = (80, 900) if kind in ('odd', 'tf', 'seq') else (max(0, cols[0] - 50), min(width, cols[-1] + 50))
    return im.crop((x0, y0, x1, y1))


def main(hooks, out):
    os.makedirs(out, exist_ok=True)
    for line in open(hooks, encoding='utf8'):
        if not line.strip():
            continue
        vid = line.split('|')[0]
        kind = vid.split('-')[0]
        im = frame(vid, kind)
        a = np.asarray(im).astype(int)
        if kind == 'handnote':
            crop = crop_note(im, a)
        elif kind == 'quiz':
            crop = crop_quiz(im, a)
        elif kind in KNOWN:
            crop = crop_text(im, a, kind)
        else:  # a style this script has not seen: use the middle of the picture
            crop = im.crop((60, 420, 1020, 1240))
        crop.save(os.path.join(out, vid + '.png'))


main(*sys.argv[1:])
