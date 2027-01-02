# Fast cuts on one shot (`scripts/fast.py`)
Many fast-feeling lift reels are one locked shot with hits on the beat, not many shots. Library numbers 7, 8, 18-22.

`fast.py IN.mp4 OUT.mp4 spec.json`, or `OUT.jpg` with times (`7.4,8.4`) for stills. It runs on a finished, graded video of any size and copies the sound. Run it with the studio's Python (`.venv`).

| Key | Look | Use |
|---|---|---|
| `"punch": [8.4, 8.9]`, `"punch_amount": 0.08` | Zoom kicks in on the hit and eases back in half a second | Every strong beat of the lift; 0.06-0.10 |
| `"stutter": [[13.2, 0.5]]` | Holds every third frame and jumps the zoom for the burst | A drum fill; one or two per reel |
| `"glitch": [[0, 0.5]]` | Rows slide sideways, red and teal bands, colour split | First half second under a line, or into the drop |
| `"neg": [15.3]` | Two negative frames | One drum hit; counts toward the flash limit |
| `"black": [[17.0, 17.2]]` | Black gap | Fails QC: black frames and frozen frames. Use `dim` |
| `"dim": [[5.17, 5.63, 0.15]]` | Picture drops to near black but keeps moving | The beat before the drop. Passes QC |
| `"labels": [{"text","at","until","x","y","h","color","font"}]` | Heavy words with a black edge | The real weight, the day, a series title |

- Stutter holds frames; it never makes a rep faster. Keep it off the hardest point of a rep so the lift still reads as real.
- Labels carry only a weight the user said or the plates show.
- Glitch plus negative plus white flash in one second fails the flashing check. Space them, and suggest a flash warning in the caption.
- Run it last, after grade and text. Then `gvs qc` on the result.
- Shapes to build with it: one heavy lift in one shot with a label and punches (48), or a glitch line and then the lift (49).
