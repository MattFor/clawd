# Drawing clips

Clawd plays two kinds of clips. Official clips play Anthropic's frames, loaded from `$XDG_DATA_HOME/clawd/official` when fetched with `clawd fetch-art`. Own clips are drawn in code at the same scale, and this page shows how.

## The pixel grid

Coordinates are fine pixels in the 24x20 rest box, with y going down. The ground is y 20.

| Part | Rest position                       |
|------|-------------------------------------|
| Body | x 4..19, y 4..15                    |
| Arms | 4x4, at x 0..3 and 20..23, y 8..11  |
| Legs | 2x4, at x 4, 8, 14 and 18, y 16..19 |
| Eyes | 2x2, at (6, 6) and (16, 6)          |

A scene may reach y -2 at the top (6 px above the head) and should stay about 36 px wide. A 51x15 window and a 40x13 tmux pane show no more.

## A clip

```python
@pix('coffee', secs=9.0)          # a once clip; the name of an older clip replaces it
def _(f, t):                       # f: the frame, t: seconds into the clip
	f.body(eyes='happy', arms=('side', 'none'), legs='sit', face='left', sq=1, st=0, dx=0, dy=0)
	f.art('mug', 18, 8)            # an ART bitmap, top-left at (x, y); flip=True mirrors it
	f.dot(x, y, 'Y'); f.rect(x, y, w, h, '8'); f.line(x0, y0, x1, y1, 'w'); f.erase(x, y, w, h)
	f.off('Meditating', 30)        # an official frame if fetched; falls back to an own body pose otherwise
	f.rest()                       # the exact rest pose
	f.say('sipping coffee')        # the activity line under the pet for this frame
```

- `body()` takes eyes `open blink shut happy sad squint wide dot x`, with an optional shift `-l -r -up -down -ul -ur -dl -dr -ll -rr` (`'open-r'`). Arms per side are `side low diag up wave front hold out none`. Legs are `stand sit tuck wide lift-l lift-r`. `face` gives a 3/4 view, `sq` squashes and `st` stretches, in px.
- `art('name', 'row', ...)` defines a bitmap in `PIXPAL` characters, with `.` for clear. `PIXPAL` is the only palette. The body characters `# s e` are for the pet alone.
- `pix(name, secs=S)` makes a once clip. `pix(name, loop=(a, b), out=o)` plays an intro to `a`, loops `a..b` and adds a `NAME_out` clip that plays when the action ends. Other options: `fps` (12), `cls` (the actions or reactions it plays for), `weight`, `min_tier`, `lo` (the pose for panes too small for pixels) and `skip` (the intro a quick return skips).
- Helpers: `ease(t)`, `lerp(a, b, t)` (eased), `hop(t, h)` (a parabola), and `beats(t, ('name', secs), ...)`, which gives `(name, seconds into it, its length)`.

The first run of a new version draws every own frame once, in well under a second, and keeps them in `~/.cache/clawd`.

## Rules

The selftest and `tools/pixcheck.py` enforce these:

- A once clip starts and ends on the exact rest pose. A loop clip starts on rest, and its outro ends on rest.
- No pixel is above y -2.
- The sleep clips meet pixel for pixel where one hands over to the next.

Keep to the look of the official frames:

- Draw props with real shapes at 1-px detail, 2 to 4 tones each, lit from the top left.
- Move at 10 to 16 fps with in-betweens. Squash 1 or 2 px before a hop or a throw, and settle after it. Hold a key pose for at least 0.3 s.
- Let the eyes follow the action, and blink every 2 to 4 s in long clips. Nothing covers the eyes for long.
- Pull a prop out at the start (reach down, squash, come up with it) and put it away at the end.
- Draw free particles (sparks, steam, notes) in light colours: the pane background is near black.
- Write the activity words plain and short: what it does, in lowercase.

## Tools

The tools need Pillow. Each takes the path of the `clawd` to load.

```sh
python3 tools/pixcheck.py clawd                          # every own clip: box, rest ends, panes it fits
python3 tools/frames.py clawd out.png Laptop 2           # every 2nd frame of a sprite, 6x
python3 tools/sheet.py clawd out.png coffee --size 51x15 --n 8 --cw 4   # as a terminal shows it
```

Add `--c256` to `sheet.py` to see the colours of a 256-colour terminal.
