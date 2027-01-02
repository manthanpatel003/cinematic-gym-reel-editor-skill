# Gym video editor for Claude Code

Turns gym clips into finished vertical reels: short relatable one-liners, dark cinematic colour, white silhouette flashes, and big text behind and in front of the body. Works on macOS, Windows and Linux.

## You need
- [Claude Code](https://claude.com/claude-code) with the `video-studio` plugin from [claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills). It is not included here.
- Python 3.12 or newer (3.13 is tested) and FFmpeg:

| System | FFmpeg |
|---|---|
| macOS | `brew install ffmpeg` |
| Windows | `winget install Gyan.FFmpeg`, then open a new terminal |
| Ubuntu, Debian | `sudo apt install ffmpeg python3-venv libegl1 libgles2` |

## Install
| System | Command |
|---|---|
| macOS, Linux | `python3 install.py` |
| Windows | `py install.py` |

Add `--update` to update later. Your `profile.json` and `data.md` are kept, and replaced files go to `Movies/GymVideoStudio/backup`.

Then in Claude Code: `/gym-video-editor` and say where the clips are.

## Differences between systems
- **Cutouts:** a Mac with Xcode tools (`xcode-select --install`) uses Apple Vision, which also keeps the weights in front of the text. Windows and Linux use MediaPipe: good when most of the body is in frame, weaker on close or cropped shots, and it leaves the weights out.
- **Big text:** uses Impact. Linux doesn't have it, so install [Anton](https://fonts.google.com/specimen/Anton) for a close match.

## What is inside
| Folder | Content |
|---|---|
| `skills/gym-video-editor` | The editing skill, its guides and example edits |
| `skills/instagram-insights` | Reads your own reel numbers; `data.md` starts empty |
| `studio` | The `gvs` command, colour looks, sound effects, fast-cut effects (`scripts/fast.py`) and the style menu (`scripts/menu.py`) |
| `tests` | Checks run on all three systems for every change |

No footage, music or account data is included. `studio/config/models/pose_landmarker_lite.task` is Google MediaPipe's pose model.
