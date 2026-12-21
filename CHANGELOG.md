# Changelog

## [Unreleased]

### Fixed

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

[1.0.0]: https://github.com/MattFor/clawd/releases/tag/v1.0.0
