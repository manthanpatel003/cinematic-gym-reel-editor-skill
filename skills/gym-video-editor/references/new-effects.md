# New effects (`scripts/fx.py`)
Vary the effects from the last reel: read its `edl.json` first. Do not build every reel on mask flash, whip, zoomblur and big words.

| Function | Look | Use for |
|---|---|---|
| `window` | Next shot appears inside the body, then the body grows past the frame | One big cut, still pose out, bright shot in |
| `outline` | Frame freezes, gym goes dark, cream line round the body | Hardest point of a rep, solo shots |
| `split` | Three stacked strips land one per beat, then one goes full screen | Legs, chest, back in one screen |
| `trail` | Ghosts of earlier real positions | Weakest so far; wide arm movement, dark wall only |
| `shake` | Camera kick and colour split for about 9 frames | The drop, heavy squat |
| `sunsweep` | Warm beam crosses on the cut | Into the sun-lit shots |
| `colourhit` | Black and white, then body colour, then the scene | Drop; red shirt or bare back |

- Not wired into `gvs build` yet. Call them from a short script with one body mask per frame (`cutout.people`).
- Body masks can join two people into one shape: keep `outline` and `trail` off spotted sets.
