# pyright: reportMissingImports=false
# Pillow is a dev-only dependency of the review tools: CI does not install it.
"""Contact sheet of clips as a terminal shows them.

sheet.py CLAWD OUT.png CLIP... [--size 51x15] [--n 8] [--cw 4] [--times 0,12,30] [--c256]
"""

import argparse

from clawdlib import grid_sheet, load, render
from PIL import ImageDraw, ImageFont


def main():
	ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
	ap.add_argument('clawd', help='path of the clawd to load')
	ap.add_argument('out', help='PNG to write')
	ap.add_argument('clips', nargs='+')
	ap.add_argument('--size', default='55x26', help='pane, COLSxROWS')
	ap.add_argument('--n', type=int, default=8, help='frames per clip, evenly spaced')
	ap.add_argument('--cw', type=int, default=6, help='cell width in px')
	ap.add_argument('--times', default='', help='seconds to show instead of --n, comma-separated')
	ap.add_argument('--c256', action='store_true', help='colours as a 256-colour terminal shows them')
	a = ap.parse_args()
	m = load(a.clawd)
	cols, rows = map(int, a.size.split('x'))
	tiles = []
	for name in a.clips:
		c = m.CLIPS[name]
		dur = (c['dur'] or c.get('cycle') or 96) * m.TICK
		times = [float(x) for x in a.times.split(',')] if a.times else [dur * i / a.n for i in range(a.n)]
		hx = m.home_of(c, cols, rows)
		for t in times:
			pose = dict(c['fn'](t / m.TICK))
			if hx:
				pose['hx'] = hx
			im = render(m, m.cells(cols, rows, pose, '', doing=m.activity(name, pose)), a.cw, a.c256)
			ImageDraw.Draw(im).text((2, 2), f'{name} {t:.1f}s', fill=(90, 90, 90), font=ImageFont.load_default())
			tiles.append(im)
	sheet = grid_sheet(tiles, a.n)
	sheet.save(a.out)
	print(a.out, sheet.size)


if __name__ == '__main__':
	main()
