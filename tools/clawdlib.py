# pyright: reportMissingImports=false
# Pillow is a dev-only dependency of the review tools: CI does not install it.
"""Shared by the review tools: load clawd as a module, render its terminal cells."""

import importlib.util
import os
import shutil
import subprocess
from importlib.machinery import SourceFileLoader

from PIL import Image, ImageDraw, ImageFont

BG = (24, 24, 27)


def load(path):
	"""clawd at PATH as a module, drawing its frames in memory (no cache) in truecolor."""
	os.environ['CLAWD_COLOR'] = 'truecolor'
	os.environ['CLAWD_NO_CACHE'] = '1'
	loader = SourceFileLoader('clawd', path)
	spec = importlib.util.spec_from_loader('clawd', loader)
	assert spec is not None
	mod = importlib.util.module_from_spec(spec)
	loader.exec_module(mod)
	return mod


def font(size):
	"""A monospace font for text cells: fontconfig's choice, else Pillow's own."""
	if shutil.which('fc-match'):
		path = subprocess.run(
			['fc-match', '-f', '%{file}', 'monospace'], check=False, capture_output=True, text=True
		).stdout
		if path and os.path.exists(path):
			return ImageFont.truetype(path, size)
	return ImageFont.load_default()


def x256(i):
	"""The RGB a 256-colour terminal shows for colour I."""
	if i < 16:
		return (
			(0, 0, 0), (205, 0, 0), (0, 205, 0), (205, 205, 0), (0, 0, 238), (205, 0, 205), (0, 205, 205), (229, 229, 229),
			(127, 127, 127), (255, 0, 0), (0, 255, 0), (255, 255, 0), (92, 92, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255),
		)[i]  # fmt: skip
	if i >= 232:
		v = 8 + 10 * (i - 232)
		return (v, v, v)
	i -= 16
	lv = (0, 95, 135, 175, 215, 255)
	return (lv[i // 36], lv[i // 6 % 6], lv[i % 6])


def colour(mod, tok, c256=False):
	if tok is None:
		return None
	if c256:
		return x256(mod.PALETTE[tok][1])
	h = mod.PALETTE[tok][0]
	return (120, 120, 120) if h is None else tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def render(mod, grid, cw, c256=False):
	"""One pane of cells as an image, each cell CW px wide and 2*CW high."""
	ch_h = cw * 2
	im = Image.new('RGB', (len(grid[0]) * cw, len(grid) * ch_h), BG)
	d = ImageDraw.Draw(im)
	fnt = font(ch_h - 2)
	for y, row in enumerate(grid):
		for x, (ch, fg, bg) in enumerate(row):
			px, py = x * cw, y * ch_h
			if ch == '▀':
				d.rectangle([px, py, px + cw - 1, py + cw - 1], fill=colour(mod, fg, c256))
				if bg:
					d.rectangle([px, py + cw, px + cw - 1, py + ch_h - 1], fill=colour(mod, bg, c256))
			elif ch == '▄':
				d.rectangle([px, py + cw, px + cw - 1, py + ch_h - 1], fill=colour(mod, fg, c256))
			elif ch == '█':
				d.rectangle([px, py, px + cw - 1, py + ch_h - 1], fill=colour(mod, fg, c256))
			elif ch != ' ':
				d.text((px, py), ch, fill=colour(mod, fg, c256) or (200, 200, 200), font=fnt)
	return im


def grid_sheet(tiles, per, gap=4, fill=(60, 60, 60)):
	"""Tiles in rows of PER."""
	w, h = tiles[0].size
	per = min(per, len(tiles))
	sheet = Image.new('RGB', (per * (w + gap), -(-len(tiles) // per) * (h + gap)), fill)
	for i, t in enumerate(tiles):
		sheet.paste(t, ((i % per) * (w + gap), (i // per) * (h + gap)))
	return sheet
