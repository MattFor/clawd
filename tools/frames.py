# pyright: reportMissingImports=false
# Pillow is a dev-only dependency of the review tools: CI does not install it.
"""Every frame of one sprite at 6x, numbered: official and own frames alike.

frames.py CLAWD OUT.png SPRITE [EVERY]
"""

import argparse

from clawdlib import BG, load
from PIL import Image, ImageDraw

ZOOM = 6


def main():
	ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
	ap.add_argument('clawd', help='path of the clawd to load')
	ap.add_argument('out', help='PNG to write')
	ap.add_argument('sprite', help='an official sprite (Laptop, Waving, ...) or an own clip name')
	ap.add_argument('every', nargs='?', type=int, default=1, help='show every Nth frame')
	a = ap.parse_args()
	m = load(a.clawd)
	w, h = m.sprite_meta(a.sprite)[:2]
	frames = m.frames_of(a.sprite)
	idxs = range(0, len(frames), a.every)
	per = max(1, min(len(idxs), 1200 // ((w + 2) * ZOOM)))
	sheet = Image.new('RGB', (per * (w + 2) * ZOOM, -(-len(idxs) // per) * (h * ZOOM + 14)), BG)
	d = ImageDraw.Draw(sheet)
	for n, i in enumerate(idxs):
		ox, oy = (n % per) * (w + 2) * ZOOM, (n // per) * (h * ZOOM + 14)
		d.text((ox + 2, oy), str(i), fill=(150, 150, 150))
		for y, row in enumerate(frames[i]):
			for x, ch in enumerate(row):
				if ch == '.':
					continue
				hx = m.PALETTE[m.CHAR_TOK[ch]][0]
				d.rectangle(
					[ox + x * ZOOM, oy + 12 + y * ZOOM, ox + (x + 1) * ZOOM - 1, oy + 12 + (y + 1) * ZOOM - 1],
					fill=tuple(int(hx[k : k + 2], 16) for k in (1, 3, 5)),
				)
	sheet.save(a.out)
	print(a.out, sheet.size)


if __name__ == '__main__':
	main()
