# Mask flash

"Flash" means this to the user, not a plain white frame. Reference: `input/references/flash_ref.mp4`.

| EDL field | What happens | Use |
|---|---|---|
| `"enter": "pop"` | the next shot's body shows as a white silhouette for the last 3 frames before the cut | most cuts |
| `"enter": "bloom"` | the silhouette swells into a glow over 4 frames, the new shot fades out of it over 7 | drop, start of poses, ending; 3-4 per reel |
| `"pulse": [28.94]` | the body in the current shot goes white for 3 frames at that source second | hook pose |

Cutouts come from Apple Vision on this Mac (`bin/personmask`), nothing is uploaded. Code: `scripts/maskflash.py`.

- **Jump cuts:** several moments from one locked-off clip with the same `cx cy tight`, each entered with `pop`. The background stays still and the person jumps. Clips where the user walks towards a fixed phone are ideal. The user calls these "jumps" too, as well as a real jump, so look for both.
- A real jump or hit right before the drop, with `bloom` on the drop shot, is the strongest moment.
- People who overlap turn white together (spotter on pulldowns). Mention it.
- **Safety:** QC fails above 6 brightness jumps in any second. Fix it by spacing flashes or softening the bloom. Never raise the limit. Suggest a "flash warning" caption when cuts come faster than one a second.
- After building, run `gvs flashes NAME` and view `flashes.png`: clean edges, right person, no half-white face.
