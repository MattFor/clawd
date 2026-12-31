# Clawd

[![CI](https://github.com/MattFor/clawd/actions/workflows/ci.yml/badge.svg)](https://github.com/MattFor/clawd/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/MattFor/clawd)](https://github.com/MattFor/clawd/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![|](https://img.shields.io/badge/-6e7681?style=flat)
[![Discord](https://img.shields.io/badge/Discord-5865F2?logo=discord&logoColor=white)](https://discord.gg/T2yNra8A9x)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-FF5E5B?logo=kofi&logoColor=white)](https://ko-fi.com/mattfor)

Terminal pet of Claude Code's mascot that acts out local coding agents and shared-compute mesh activity.

Unofficial fan project. Not affiliated with or endorsed by [Anthropic](https://www.anthropic.com). Claude and Clawd are Anthropic's trademarks; this repository contains none of Anthropic's art.

<table>
<tr>
<td align="center"><img src="docs/images/work-code.gif" width="390" alt="Clawd typing at a desk computer in a terminal while an agent edits README.md"><br>Editing a file</td>
<td align="center"><img src="docs/images/wait-hop.gif" width="390" alt="Clawd hopping beside an exclamation and question mark while Claude waits for pytest approval"><br>Waiting for approval</td>
</tr>
<tr>
<td align="center"><img src="docs/images/celebrate.gif" width="390" alt="Clawd hopping under confetti after a working agent finishes its turn"><br>Agent finished</td>
<td align="center"><img src="docs/images/mesh-tube.gif" width="390" alt="Clawd sending a capsule up a pneumatic tube during a shared-compute send call"><br>Sending over shared-compute</td>
</tr>
</table>

## Features

- Acts out coding agent tool calls with scenes for editing, shell commands, reading, web fetches, search, thinking, messages and subagents.
- Escalates when an agent waits for approval (raised arm, waving, foot tap, hopping), celebrates finished turns and shakes on errors.
- Follows the shared-compute mesh with scenes for messages, remote jobs, file transfers, status checks and host changes.
- Fits any terminal or tmux pane from 1x1 up to 200x60 with a status line, idle vignettes and a sleep cycle.
- Runs on Python's standard library alone with its own scenes, and loads Anthropic's official frames when fetched with `clawd fetch-art`.

## Requirements

Python 3.11 or newer. Agent state reads [agent-top](https://github.com/MattFor/agent-top) or `shared-compute sessions`, and mesh events read `shared-compute`; without them Clawd runs as a standalone pet. The floating window needs XFCE with `xfce4-terminal`, `wmctrl`, `xdotool`, `xprop` and `xrandr`.

## Install

```sh
git clone https://github.com/MattFor/clawd.git
cd clawd && ./install
clawd fetch-art
```

`./install` copies `clawd` and `clawd-toggle` into `~/.local/bin` and binds Super+B on XFCE. `clawd fetch-art` (or `./install --fetch-art`) is optional. It downloads Anthropic's official frames into `$XDG_DATA_HOME/clawd/official` for personal use. Run it again after an update to get new frames.

## Usage

```sh
clawd                               # run the pet in this terminal or tmux pane
clawd-toggle                        # open or close the floating window (Super+B)
clawd fetch-art                     # download optional official frames for personal use
clawd --list                        # list every animation, its kind and length
clawd --anim work_mesh_run          # play one animation once
clawd --anim coffee --size 40x13    # play one animation at a fixed pane size
clawd --selftest                    # run the self-tests
```

Keys: `q` quits, `d` toggles the desk ledge, `t` toggles accessories, and any other key pokes the pet. Run `clawd -h` for environment variables. To add or redraw a scene, see [docs/drawing-clips.md](docs/drawing-clips.md).

## License

MIT, see [LICENSE](LICENSE). By [MattFor](https://github.com/MattFor).

Clawd is [Anthropic](https://www.anthropic.com)'s mascot. This repository contains none of Anthropic's art; see [NOTICE](NOTICE).
