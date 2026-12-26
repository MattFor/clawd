"""Offline tests for clawd's official-art loader and fetch-art parsers.

All fixtures are synthetic geometric shapes generated locally; no network calls
are made and no third-party art is included.
"""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
CLAWD_PATH = REPO / 'clawd'


@contextlib.contextmanager
def load_clawd(xdg_data_home: str, name: str = 'clawd_test_mod'):
	"""Load the clawd script as a fresh module under an isolated XDG_DATA_HOME."""
	env = {'XDG_DATA_HOME': xdg_data_home, 'CLAWD_NO_CACHE': '1', 'CLAWD_COLOR': 'plain'}
	with mock.patch.dict(os.environ, env):
		loader = importlib.machinery.SourceFileLoader(name, str(CLAWD_PATH))
		spec = importlib.util.spec_from_loader(name, loader)
		assert spec is not None
		mod = importlib.util.module_from_spec(spec)
		loader.exec_module(mod)
		yield mod


def make_gif(width: int, height: int, palette: list[tuple[int, int, int]], frames: list[list[int]], trans: int = 0):
	"""Encode a minimal valid GIF89a using uncompressed LZW (clear codes only)."""
	bits = max(2, (len(palette) - 1).bit_length())
	pal_size = 1 << bits
	padded = palette + [(0, 0, 0)] * (pal_size - len(palette))
	out = bytearray(b'GIF89a')
	out += struct.pack('<HHBBB', width, height, 0x80 | ((bits - 1) << 4) | (bits - 1), trans, 0)
	for r, g, b in padded:
		out += bytes((r, g, b))

	min_code = max(2, bits)
	clear_code = 1 << min_code
	end_code = clear_code + 1
	code_size = min_code + 1
	max_run = (1 << min_code) - 2

	def pack_lzw(indices: list[int]) -> bytes:
		buf = 0
		nbits = 0
		stream = bytearray()

		def emit(code: int) -> None:
			nonlocal buf, nbits
			buf |= code << nbits
			nbits += code_size
			while nbits >= 8:
				stream.append(buf & 0xFF)
				buf >>= 8
				nbits -= 8

		emit(clear_code)
		since_clear = 0
		for idx in indices:
			emit(idx)
			since_clear += 1
			if since_clear >= max_run:
				emit(clear_code)
				since_clear = 0
		emit(end_code)
		if nbits:
			stream.append(buf & 0xFF)
		# Wrap in GIF sub-blocks (at most 255 bytes each)
		blocks = bytearray()
		for i in range(0, len(stream), 255):
			chunk = stream[i : i + 255]
			blocks.append(len(chunk))
			blocks += chunk
		blocks.append(0)
		return bytes(blocks)

	for indices in frames:
		# Graphic Control Extension: disposal=2 (restore background), transparent index enabled
		out += bytes((0x21, 0xF9, 4, (2 << 2) | 1, 5, 0, trans, 0))
		out += bytes((0x2C,)) + struct.pack('<HHHHB', 0, 0, width, height, 0)
		out.append(min_code)
		out += pack_lzw(indices)
	out.append(0x3B)
	return bytes(out)


def scale_grid(w: int, h: int, pixels: list[int], factor: int) -> tuple[int, int, list[int]]:
	out = []
	for y in range(h):
		row = []
		for x in range(w):
			row.extend([pixels[y * w + x]] * factor)
		for _ in range(factor):
			out.extend(row)
	return w * factor, h * factor, out


def synthetic_cli_rows():
	"""A small synthetic 9x3 geometric block character (not Anthropic's art)."""
	r0 = ' ▌▚███▚█'
	r1 = '▄▌█████▐▄'
	r2 = ' ▘▘   ▘▘ '
	left_eyes = '▚███▚█'
	right_eyes = '█▚███▚'
	feet_l = ' ▘▘      '
	feet_r = '      ▘▘ '
	return r0, r1, r2, left_eyes, right_eyes, feet_l, feet_r


class LoaderTests(unittest.TestCase):
	def test_runs_without_official_folder(self):
		with tempfile.TemporaryDirectory() as tmp, load_clawd(tmp, 'clawd_empty') as m:
			self.assertEqual(m.sprites(), {})
			self.assertIsNone(m.cli_art())
			self.assertEqual(m.frames_of('Laptop'), ())
			self.assertEqual(m.frame_grid(('Laptop', 0), True), ((), 0, 0))
			for off_clip in ('code_laptop', 'terminal', 'think_bubble', 'hula', 'kart_race', 'lurk'):
				self.assertNotIn(off_clip, m.CLIPS)
			for own_clip in ('work_code', 'work_shell', 'work_think', 'work_busy', 'coffee', 'wait_wave', 'stroll'):
				self.assertIn(own_clip, m.CLIPS)
			# Own T1 silhouette renders and responds to turn angles and hops
			rest_t1 = m.compose(10, 5, m.P(), '1 work')
			self.assertTrue(any(ch != ' ' for r in rest_t1[1:4] for ch in r))
			self.assertEqual(rest_t1[4].strip(), '1 work')
			turn_t1 = m.compose(10, 5, m.CLIPS['cli_turn']['fn'](8.0))
			self.assertNotEqual(turn_t1[1:4], rest_t1[1:4])
			self.assertTrue(m.compose(19, 9, m.P(dy=-4))[0].strip())
			# Pix.off falls back to distinct own poses when official sprites are absent
			walk_l = m.Pix().off('Walking', 5).px
			walk_r = m.Pix().off('Walking', 5, raw=True).px
			wave = m.Pix().off('Waving', 4).px
			self.assertTrue(walk_l and walk_r and wave)
			self.assertNotEqual(walk_l, walk_r)
			self.assertNotEqual(walk_l, wave)
			# Director walk_pose falls back cleanly without Walking/Running sprites
			d = m.Director()
			d.walk = (0, 20, 0.0, 1.0, False)
			wp = d.walk_pose(0.5)
			self.assertNotIn('frame', wp)
			self.assertEqual(wp['facing'], 'right')

	def test_corrupt_official_files_fall_back_safely(self):
		with tempfile.TemporaryDirectory() as tmp:
			off = Path(tmp) / 'clawd' / 'official'
			off.mkdir(parents=True)
			(off / 'sprites.json').write_text('{not valid json', encoding='utf-8')
			(off / 'cli.json').write_text('[]', encoding='utf-8')
			with load_clawd(tmp, 'clawd_corrupt') as m:
				self.assertEqual(m.sprites(), {})
				self.assertIsNone(m.cli_art())

	def test_loads_official_sprites_and_cli_when_present(self):
		with tempfile.TemporaryDirectory() as tmp:
			off = Path(tmp) / 'clawd' / 'official'
			off.mkdir(parents=True)
			# Synthetic 4x4 sprite plus a 24x20 Hula sprite with body/shade/eye/skirt colours
			hula_base = ['.'] * (24 * 20)
			for y in range(4, 16):
				for x in range(4, 20):
					hula_base[y * 24 + x] = '0'
			for x in (6, 7, 16, 17):
				for y in (6, 7):
					hula_base[y * 24 + x] = '1'
			for x in range(4, 20):
				hula_base[15 * 24 + x] = '2'
			sprites_data = {
				'DemoBox': [4, 4, 2, 0, ['#aa4422', '#223344'], '0000011001100000', ['50,60']],
				'Hula': [24, 20, 12, 4, ['#d97757', '#141413', '#55aa55'], ''.join(hula_base), []],
			}
			r0, r1, r2, left_eyes, right_eyes, feet_l, feet_r = synthetic_cli_rows()
			cli_data = {
				'arms': {'down': [r0[:2], '', r1[:2], r1[7:9]], 'up': ['▗▟', '▄', ' ▜', '█▘']},
				'eyes': {'open': r0[2:8], 'left': left_eyes, 'right': right_eyes, 'closed': '▄███▄█', 'wink': '▚███▄█'},
				'feet': {'both': r2, 'left': feet_l, 'right': feet_r},
				'facing': {'edge': ['   ▐██   ', '   ▐██   ', '   ▘ ▘   ']},
			}
			(off / 'sprites.json').write_text(json.dumps(sprites_data), encoding='utf-8')
			(off / 'cli.json').write_text(json.dumps(cli_data), encoding='utf-8')

			with load_clawd(tmp, 'clawd_populated') as m:
				sp = m.sprites()
				self.assertIn('DemoBox', sp)
				self.assertIn('HulaOn', sp)
				frames = m.frames_of('DemoBox', flip=False)
				self.assertEqual(len(frames), 2)
				self.assertNotEqual(frames[0], frames[1])
				art = m.cli_art()
				self.assertIsNotNone(art)
				self.assertEqual(m.cli_rows(m.CLI_REST), (r0.ljust(9), r1, r2))
				screen = m.compose(10, 5, m.P(), '1 work')
				self.assertEqual([r.rstrip() for r in screen[1:4]], [r.rstrip() for r in (r0.ljust(9), r1, r2)])

	def test_cli_help_and_list_without_official_folder(self):
		with tempfile.TemporaryDirectory() as tmp:
			env = dict(os.environ, XDG_DATA_HOME=tmp, CLAWD_NO_CACHE='1')
			res_help = subprocess.run(
				[sys.executable, str(CLAWD_PATH), '--help'], check=False, env=env, capture_output=True, text=True
			)
			self.assertEqual(res_help.returncode, 0)
			self.assertIn('fetch-art', res_help.stdout)
			res_list = subprocess.run(
				[sys.executable, str(CLAWD_PATH), '--list'], check=False, env=env, capture_output=True, text=True
			)
			self.assertEqual(res_list.returncode, 0)
			self.assertIn('work_code', res_list.stdout)
			self.assertNotIn('code_laptop', res_list.stdout)


class ParserTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls._tmp = tempfile.TemporaryDirectory()
		cls._cm = load_clawd(cls._tmp.name, 'clawd_parsers')
		cls.m = cls._cm.__enter__()

	@classmethod
	def tearDownClass(cls):
		cls._cm.__exit__(None, None, None)
		cls._tmp.cleanup()

	def test_quest_script_urls(self):
		html = (
			'<!doctype html><head>'
			'<link rel="modulepreload" href="assets/quest-bundle.js">'
			'</head><body><script type="module">import { start } from "./assets/quest-bundle.js";</script></body>'
		)
		self.assertEqual(
			self.m.quest_script_urls('https://example.test/game', html),
			['https://example.test/game/assets/quest-bundle.js'],
		)
		self.assertEqual(self.m.quest_script_urls('https://example.test/game/', '<html><body>none</body></html>'), [])

	def test_parse_quest_js_structural(self):
		# Deliberately uses a different variable name (not Ja) to verify structural extraction
		js = (
			'const spriteMap={DemoSquare:{cat:"Test",w:4,h:4,fps:12,'
			'palette:["#aa4422","#223344"],'
			'base:"0000011001100000",'
			'deltas:["50,60"],'
			'a0:[0,1,4,2]}};export function init(){return spriteMap;}'
		)
		parsed = self.m.parse_quest_js(js)
		self.assertEqual(list(parsed.keys()), ['DemoSquare'])
		self.assertEqual(
			parsed['DemoSquare'],
			[4, 4, 2.0, 1, ['#aa4422', '#223344'], '0000011001100000', ['50,60']],
		)
		# A box taller than the 16-px body holds a hat: the body's top is below it
		hat = js.replace('a0:[0,1,4,2]', 'a0:[0,3,24,28]')
		self.assertEqual(self.m.parse_quest_js(hat)['DemoSquare'][3], 15)
		with self.assertRaises(ValueError):
			self.m.parse_quest_js('const x = 42;')

	def test_holidays(self):
		for day, want in (((12, 20), False), ((12, 21), True), ((1, 2), True), ((1, 3), False), ((7, 1), False)):
			now = mock.Mock(tm_mon=day[0], tm_mday=day[1])
			with mock.patch.object(self.m.time, 'localtime', return_value=now):
				self.assertEqual(self.m.holidays(), want, day)

	def test_gif_sprite_1x_and_scaled(self):
		pal = [(0, 0, 0), (200, 90, 60), (40, 60, 80)]
		# 6x5 canvas with a 4x3 synthetic shape inside (1-px transparent border)
		f0 = [
			0,
			0,
			0,
			0,
			0,
			0,
			0,
			1,
			1,
			1,
			1,
			0,
			0,
			1,
			2,
			1,
			2,
			0,
			0,
			1,
			1,
			1,
			1,
			0,
			0,
			0,
			0,
			0,
			0,
			0,
		]
		f1 = list(f0)
		f1[2 * 6 + 2] = 1
		f1[2 * 6 + 3] = 2

		raw_1x = make_gif(6, 5, pal, [f0, f1], trans=0)
		sp1 = self.m.gif_sprite(raw_1x)
		self.assertEqual(sp1[:2], [4, 3])
		self.assertEqual(set(sp1[4]), {'#c85a3c', '#283c50'})
		self.assertEqual(len(sp1[6]), 1)
		self.assertTrue(sp1[6][0])

		w4, h4, sf0 = scale_grid(6, 5, f0, 4)
		_, _, sf1 = scale_grid(6, 5, f1, 4)
		raw_4x = make_gif(w4, h4, pal, [sf0, sf1], trans=0)
		sp4 = self.m.gif_sprite(raw_4x)
		self.assertEqual(sp4[:2], [4, 3])
		self.assertEqual(set(sp4[4]), {'#c85a3c', '#283c50'})
		self.assertEqual(len(sp4[6]), 1)

		with self.assertRaises(ValueError):
			self.m.gif_sprite(b'not a gif')

	def test_extract_cli_utf16_and_js_text(self):
		r0, r1, r2, left_eyes, right_eyes, feet_l, feet_r = synthetic_cli_rows()
		edge_row = '   ▐██   '
		edge_feet = '   ▘ ▘   '
		# Synthetic UTF-16LE blob mirroring the pool layout
		pool_text = (
			f'{r0}\n{r1}\n{r2} \u2582{right_eyes} ▜█▘{feet_r}{feet_l}     ▄▗▟{r2}{left_eyes}'
			f'xxx{edge_row}yyy{edge_feet}zzz'
		)
		utf16_blob = b'\x00' * 16 + pool_text.encode('utf-16le') + b'\x00' * 16
		got_bin = self.m.extract_cli_bytes(utf16_blob)
		self.assertIsNotNone(got_bin)
		self.assertEqual(got_bin['eyes']['open'], r0[2:8])
		self.assertEqual(got_bin['eyes']['left'], left_eyes)
		self.assertEqual(got_bin['eyes']['right'], right_eyes)
		self.assertEqual(got_bin['eyes']['closed'], '▄███▄█')
		self.assertEqual(got_bin['eyes']['wink'], '▚███▄█')
		self.assertEqual(got_bin['feet'], {'both': r2, 'left': feet_l, 'right': feet_r})
		self.assertEqual(got_bin['arms']['down'], [r0[:2], '', r1[:2], r1[7:9]])
		self.assertEqual(got_bin['arms']['up'], ['▗▟', '▄', ' ▜', '█▘'])
		self.assertEqual(got_bin['arms']['one-up'], [r0[:2], '▄', r1[:2], '█▘'])
		self.assertEqual(got_bin['facing'].get('edge'), [edge_row, edge_row, edge_feet])
		# Rows stored end to end after a stray space, as Claude Code 2.1.355 has them
		joined = pool_text.replace(f'{edge_row}yyy{edge_feet}', f'  ▐██████ {edge_row}{edge_feet}')
		got_joined = self.m.extract_cli_bytes(joined.encode('utf-16le'))
		self.assertEqual(got_joined['facing'].get('edge'), [edge_row, edge_row, edge_feet])

		# Synthetic UTF-8 JS fixture with \uXXXX escapes
		js_src = (
			f'const p="{r0}\\n{r1}\\n{r2}";'
			f'const e=["{left_eyes}","{right_eyes}","\\u2582"];'
			f'const f=["{feet_l}","{feet_r}"];'
			f'const a=["\\u2597\\u259f","\\u2584"," \\u259c","\\u2588\\u2598"];'
		)
		with tempfile.TemporaryDirectory() as d:
			p = Path(d) / 'cli.js'
			p.write_text(js_src, encoding='utf-8')
			got_js = self.m.extract_cli([str(p)])
		self.assertIsNotNone(got_js)
		self.assertEqual(got_js['eyes']['open'], r0[2:8])
		self.assertEqual(got_js['feet']['left'], feet_l)
		self.assertEqual(got_js['feet']['right'], feet_r)

	def test_fetch_art_orchestration_offline(self):
		pal = [(0, 0, 0), (200, 90, 60), (40, 60, 80)]
		f0 = [0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1, 2, 1, 2, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
		gif_bytes = make_gif(6, 5, pal, [f0], trans=0)
		html = b'<script src="season.js"></script><link rel="modulepreload" href="game.js">'
		js = b'var tbl={DemoBox:{w:4,h:4,a0:[0,0,4,4],palette:["#aa4422"],base:"0000000000000000",deltas:[]}};'
		r0, r1, r2, left_eyes, right_eyes, feet_l, feet_r = synthetic_cli_rows()
		cli_fixture = f'{r0}\n{r1}\n{r2} \u2582{right_eyes} ▜█▘{feet_r}{feet_l}     ▄▗▟{r2}{left_eyes}'.encode(
			'utf-16le'
		)

		def fake_get(url):
			if url == self.m.QUEST_PAGE:
				return 200, 'https://claude.dev/game/', 'text/html', html
			if url == 'https://claude.dev/game/game.js':
				return 200, url, 'text/javascript', js
			if url == 'https://claude.dev/game/season.js':
				return 200, url, 'text/javascript', b'{let p=1}'
			if 'Lurking' in url:
				return 200, url, 'image/gif', gif_bytes
			if 'RacingCar' in url:
				return 403, url, 'text/html', b'<html>login</html>'
			return 404, url, 'text/plain', b'missing'

		with tempfile.TemporaryDirectory() as tmp:
			cli_path = Path(tmp) / 'fake-claude'
			cli_path.write_bytes(cli_fixture)
			buf = io.StringIO()
			with (
				mock.patch.dict(os.environ, {'XDG_DATA_HOME': tmp}),
				mock.patch.object(self.m, 'art_get', side_effect=fake_get),
				mock.patch.object(self.m, 'claude_files', return_value=[str(cli_path)]),
				contextlib.redirect_stdout(buf),
			):
				rc = self.m.fetch_art(yes=True)
			self.assertEqual(rc, 0)
			out_text = buf.getvalue()
			self.assertIn('Anthropic', out_text)
			self.assertIn('Skip RacingCar', out_text)
			sp = json.loads((Path(tmp) / 'clawd' / 'official' / 'sprites.json').read_text(encoding='utf-8'))
			self.assertEqual(set(sp.keys()), {'DemoBox', 'Lurking'})
			cli = json.loads((Path(tmp) / 'clawd' / 'official' / 'cli.json').read_text(encoding='utf-8'))
			self.assertEqual(cli['eyes']['open'], r0[2:8])

			# A GIF that fails on a later run keeps its earlier copy
			with (
				mock.patch.dict(os.environ, {'XDG_DATA_HOME': tmp}),
				mock.patch.object(
					self.m,
					'art_get',
					side_effect=lambda u: (503, u, 'text/plain', b'') if 'Lurking' in u else fake_get(u),
				),
				mock.patch.object(self.m, 'claude_files', return_value=[]),
				contextlib.redirect_stdout(io.StringIO()),
			):
				self.assertEqual(self.m.fetch_art(yes=True), 0)
			again = json.loads((Path(tmp) / 'clawd' / 'official' / 'sprites.json').read_text(encoding='utf-8'))
			self.assertEqual(again['Lurking'], sp['Lurking'])

			# Missing quest page fails clearly without crashing
			err = io.StringIO()
			with (
				mock.patch.dict(os.environ, {'XDG_DATA_HOME': tmp}),
				mock.patch.object(self.m, 'art_get', return_value=(404, self.m.QUEST_PAGE, 'text/plain', b'')),
				contextlib.redirect_stdout(io.StringIO()),
				contextlib.redirect_stderr(err),
			):
				rc_fail = self.m.fetch_art(yes=True)
			self.assertEqual(rc_fail, 1)
			self.assertIn('404', err.getvalue())


class MeshTests(unittest.TestCase):
	def test_a_slow_daemon_call_leaves_no_child(self):
		with tempfile.TemporaryDirectory() as tmp, load_clawd(tmp) as clawd:
			pid = Path(tmp) / 'pid'
			env = {'CLAWD_MESH_SOURCE': f"sleep 60 & echo $! > '{pid}'; wait"}
			with mock.patch.dict(os.environ, env), mock.patch.object(clawd, 'MESH_WAIT', 0.5):
				self.assertIsNone(clawd.mesh_poll(False))
			stat = Path(f'/proc/{int(pid.read_text())}/stat')
			for _ in range(50):
				try:
					if stat.read_text().rsplit(')', 1)[1].split()[0] == 'Z':
						return
				except OSError:
					return
				time.sleep(0.05)
			self.fail('the timed-out command left its child running')

	def test_reads_the_answer(self):
		with tempfile.TemporaryDirectory() as tmp, load_clawd(tmp) as clawd:
			with mock.patch.dict(os.environ, {'CLAWD_MESH_SOURCE': 'echo \'{"status": {"name": "a"}}\''}):
				self.assertEqual(clawd.mesh_poll(True), {'status': {'name': 'a'}})
			with mock.patch.dict(os.environ, {'CLAWD_MESH_SOURCE': 'echo no'}):
				self.assertIsNone(clawd.mesh_poll(True))


if __name__ == '__main__':
	unittest.main()
