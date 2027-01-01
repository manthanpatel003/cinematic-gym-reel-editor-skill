# Gym Video Studio

In Claude Code: `/gym-video-editor` and say where the clips are.

By hand:

    ./gvs doctor        (Windows PowerShell: .\gvs.cmd doctor)
    ./gvs ingest legday ~/Desktop/gym
    ./gvs analyze legday
    ./gvs draft legday --style aggressive-gym --duration 25 --music assets/music/track.wav
    ./gvs grade-test legday
    ./gvs build legday --fast
    ./gvs build legday
    ./gvs qc legday
    ./gvs review legday --notes "..."
    ./gvs approve legday

Originals are never changed. Edit `reports/legday/edl.json` to change shots, then build again.
`config/profile.json` holds your defaults, `config/styles.json` the five styles.
`./gvs clean legday` removes the render cache.
