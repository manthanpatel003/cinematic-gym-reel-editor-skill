# The leg-day look (`gym-moody`)

The user called the wide leg-day reel's grade "perfect" (29 Dec 2026). It is the default. Do not swap it unless asked.

Modelled on four reels the user saved: `input/references/VID_*.mp4`. What they share, measured: median lightness 1-11 of 100 in the darkest gym shots, neutral shadows, average chroma 2-6 (the user's raw clips are 5-9), warm skin, lights and white shirts left bright.

| Part | Setting |
|---|---|
| Look | `gym-moody`, intensity 0.92 (`gym_moody()` in `scripts/grade.py`) |
| Auto correction, hero match, skin guard | all off: they turned dark shots purple or washed out |
| Finish | grain 4, vignette 0.3 |
| Curve | mids pulled down (gamma 1.5), skin pulled down less (1.23), highlights roll off at 0.94 |
| Colour kept | reds and skin 78-84 %, yellow plates 78 %, blue 58 %, green and teal 50 %, purple 30 % |

Exposure per shot does the real work. Values that held up:
- normal gym light 0 to 0.2; dim corners and leg extension 0.3; doorway silhouettes 0.25; dark close-up rows 0.55; headlight ride 1.0
- bright selfie or bare back: -0.3
- orange skin on dim, warm footage: `"saturation": 0.8`

Face must stay readable at phone brightness. If a frame is nearly all black, raise exposure, never the black level.

# Framing
- **Wide 1920x1080** when face and equipment must both show. The user's landscape 4K clips fit without loss. In Reels it plays with black above and below: say so.
- **Vertical 1080x1920** for full-screen reels. The user asked for it on back day.
- `tight` (0.55-1) crops in, `cx` `cy` place it. Mix wide, medium and close. Below 0.55 the picture gets soft.

## Favourite: sun on the body
The user's favourite style: "the way sun kisses (slaps)". Reference shots: s01, s15, s28 and s29 in `examples/chestday-depth-text.edl.json`.
- Real sunbeam from a door or window, dark background, one slow action such as wrapping wrists.
- `gym-moody` with exposure 0.10-0.15. Higher burns out the shirt; keep some folds visible.
- Leave the shadows black. Never fake a beam on a flat-lit clip.
- Tell them when filming: stand where the beam crosses the chest and face, with the camera facing the dark side.
