#!/bin/sh
# Copies the studio and skills into place. Stops if they already exist.
set -e
D="$(cd "$(dirname "$0")" && pwd)"
T="$HOME/Movies/GymVideoStudio"
for x in "$T" "$HOME/.claude/skills/gym-video-editor" "$HOME/.claude/skills/instagram-insights"; do
  [ -e "$x" ] && { echo "Already exists, nothing changed: $x"; exit 1; }
done
mkdir -p "$HOME/.claude/skills" "$HOME/Movies"
cp -R "$D/studio" "$T"
cp -R "$D/skills/gym-video-editor" "$D/skills/instagram-insights" "$HOME/.claude/skills/"
python3 -m venv "$T/.venv"
"$T/.venv/bin/pip" install -r "$T/requirements.txt"
chmod +x "$T/gvs"
"$T/gvs" doctor
