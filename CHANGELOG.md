# Changelog

## [1.2.0] - 20:20 CET 26-12-2026

### Added

- A climbing scene: Clawd climbs a brick wall with coloured holds and cheers at the top. It needs no official frames, and uses them when they are there.

### Fixed

- The shaft of the hammer now meets the middle of its head in every pose.

## [1.1.0] - 18:43 CET 26-12-2026

Run `clawd fetch-art` once after this update to get the new official frames.

### Added

- Scenes for Anthropic's new official frames: hot cocoa, sunglasses, heat, shivering, freezing solid, ice skating, a long stretch and a flip.
- Two holiday scenes from 21 December to 2 January: a dance in a Santa hat and a ride in a reindeer sleigh.
- Two more celebrations for a finished agent: a flip, and a star held up high.
- A cooking scene after the one in Claude Code. It needs no official frames.
- Uploads and downloads through connectors now show Clawd carrying the file, as Claude Code does.

### Changed

- `clawd fetch-art` keeps the earlier copy of a GIF that fails to download.

### Fixed

- `clawd fetch-art` works with the current game page, which loads a second script.
- `clawd fetch-art` reads every angle of the start-up mascot from current Claude Code versions.
- Clawd no longer flashes in the middle of the pane while it is out for a run.
- A quick second press of Super+B no longer opens a second window.
- A shared-compute call that takes too long is ended with its child processes. On Android they stayed behind, stopped, until the phone restarted.

## [1.0.0] - 06:36 CET 20-12-2026

First public release.

### Added

- `clawd`: single-file Python terminal pet of Claude Code's mascot that scales from a 1x1 pane to 200x60.
- Pixel-art animations for coding-agent tool calls, approval prompts, turn finishes, errors, idle vignettes and a sleep cycle.
- Shared-compute mesh animations for messages, remote jobs, file transfers, status checks and host changes.
- `clawd-toggle`: always-on-top XFCE window toggled with Super+B that restores its last position and size.
- Optional `clawd fetch-art` (and `./install --fetch-art`) to download Anthropic's official frames and read a local Claude Code start-up mascot into `$XDG_DATA_HOME/clawd/official` for personal use.

[1.2.0]: https://github.com/MattFor/clawd/releases/tag/v1.2.0
[1.1.0]: https://github.com/MattFor/clawd/releases/tag/v1.1.0
[1.0.0]: https://github.com/MattFor/clawd/releases/tag/v1.0.0
