# Big text behind and in front of the body

The user loves this effect. Use it in every reel unless they say otherwise.

Per shot: `"text": [{"word","layer","y","h","w","x","at","until"}]`
- `layer`: `behind` (body and dumbbells cover the letters) or `front`.
- `y` centre and `h` height as a share of the frame; `w` width, default 0.96. `at` / `until` in seconds from the shot start.

| Rule | Why |
|---|---|
| Plenty of text: about one text shot every 5 s, one story from first word to last | The user asked for more text. Leave lifts without words in between |
| Big word `behind` at y 0.20-0.27, h 0.24-0.32 | The head and arms cut into it |
| Smaller word `front` at y about 0.78-0.80, h 0.14-0.15, w 0.8 | Shows both layers in one shot |
| Second word lands on a hit, 0.6-1.3 s after the first | Reads in order |
| At most a third of the word covered, held 1.4 s or more | Must be readable |
| Words are a hard truth, tied to the song's title when it fits | Example: HE USED / TO BE ... DIFFERENT |

The cutout follows the main subject, equipment included (`bin/subjectmask`). If a rack or beam cuts the letters, put `"cutout": "person"` on the shot. Code: `scripts/depthtext.py`. Example: `examples/chestday-depth-text.edl.json`.
View the text shots at full size before delivery: clean hair edges, no missing letters.
