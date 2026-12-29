# Gym video editor for Claude Code

Turns gym clips into finished vertical reels: dark cinematic colour, white silhouette flashes, and big text behind and in front of the body.

## Needs
- macOS with Xcode command line tools (`xcode-select --install`)
- Python 3.13 and FFmpeg
- Claude Code with the `video-studio` plugin, which is not included here

## Install
    ./install.sh

Then in Claude Code: `/gym-video-editor` and say where the clips are.

## What is inside
| Folder | Content |
|---|---|
| `skills/gym-video-editor` | The editing skill, its guides and three example edits |
| `skills/instagram-insights` | Reads your own reel numbers; `data.md` starts empty |
| `studio` | The `gvs` command, colour looks and sound effects |

No footage, music or account data is included. `studio/config/models/pose_landmarker_lite.task` is Google MediaPipe's pose model.
