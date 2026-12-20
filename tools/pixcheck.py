"""Each own clip's box, rest ends and the panes it fits; exit 1 when one breaks a rule.

pixcheck.py CLAWD [NAME...]
"""

import argparse
import sys

from clawdlib import load

SIZES = ((51, 15), (40, 13), (37, 15), (55, 26), (30, 10), (120, 40), (12, 5))
TOP = -2  # the highest row a 51x15 window and a 40x13 pane show: 6 px above the head


def problems(m, name):
	top, frames = m.gen_sprite(name)[3:5]
	c, rest, n = m.CLIPS[name], m.rest_frames(name), len(frames)
	out = []
	chained = c['cat'] in ('sleep', 'transition') and not name.endswith(
		'_out'
	)  # the sleep clips meet each other pixel for pixel (the selftest checks it)
	if 0 not in rest and not chained:
		out.append('frame 0 is not rest')
	if c['dur'] is not None and n - 1 not in rest and not chained:
		out.append('last frame is not rest')
	if c.get('outro') and n - 1 not in rest:
		out.append('outro does not end on rest')
	if 4 - top < TOP:
		out.append(f'reaches y {4 - top}: too tall for 51x15 and 40x13 (y >= {TOP})')
	return out


def main():
	ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
	ap.add_argument('clawd', help='path of the clawd to load')
	ap.add_argument('names', nargs='*', help='own clips to check (default: all)')
	a = ap.parse_args()
	m = load(a.clawd)
	bad = 0
	for name in a.names or sorted(m.PIXSPECS):
		if name not in m.PIXSPECS:
			print(f'{name}: not an own clip')
			bad += 1
			continue
		w, h, cx, top, frames, _ = m.gen_sprite(name)
		x0, y0 = 12 - (w - cx), 4 - top
		c = m.CLIPS[name]
		found = problems(m, name)
		fits = ' '.join(f'{x}x{y}:{"y" if m.frames_fit(c, x, y) else "-"}' for x, y in SIZES)
		kind = 'once' if c['dur'] is not None else 'loop'
		box = f'x{x0}..{x0 + w - 1} y{y0}..{y0 + h - 1} ({w}x{h})'
		print(
			f'{name:22s} {kind} {len(frames):4d} fr @{c["fps"]} box {box} tiers {c["min_tier"]}+  {fits}  {"; ".join(found) or "ok"}'
		)
		bad += bool(found)
	sys.exit(1 if bad else 0)


if __name__ == '__main__':
	main()
