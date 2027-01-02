# Extra transitions (`scripts/moves.py`)
Set per shot as `enter`, meaning how the shot arrives. They run last, on top of text and mask flash.

| Field | Look | Use for |
|---|---|---|
| `"enter": "blink"` | Two soft lids close and open; a thin slit stays, so there is no black frame | Soft songs, a reveal, line 1 to line 2 |
| `"enter": "whip"` | Sideways smear for 4 frames each side | Fast songs, between lifts |
| `"enter": "zoomblur"` | Blur outward from the middle | Fast songs, into a close shot |
| `"echo": 0.8` | Bright trails behind the movement | One fast rep, not more |

## Follow the song
- Measure the song first. Look for a quiet gap, then a lift, or a drum roll, then a drop.
- Soft: start the reel inside the quiet part and put the blink on the lift.
- Fast: hold one shot through the quiet part, cut once per drum hit in the roll, then put the strongest shot on the drop.
- `music.beats` are in song time. `music.start` is where the song begins in the reel.

## Hooks that go with these
- Open on the face mid-strain, close enough to fill the frame, words on screen from frame 0.
- Keep the back or the pose for the answer. In a soft reel the answer comes by about 3.5 s.

## Learned while building
- Keep at most two white flashes in any one second: each makes about three brightness jumps, and the check fails above 6 in a second (`mask-flash.md`). For more hits, use `whip` or a hard cut for the other drum hits.
- Songs from Edits can sit up to 0.05 s off the cuts. Measure the hit at the reveal, then move `music.start` and every beat together: hit late, start later; hit early, start earlier.
- Soft text: keep words on the shirt or a dark wall. Split a long line in two rather than let it run over a bright wall or a machine.
- View the words at full size. Tails of p, y and commas were once cut off, and small sheets hid it.
- Examples: `examples/newyear-blink.edl.json`, `examples/drumroll-drop.edl.json`.

## Mixing
- Mix workouts (legs, chest, back, sun-lit shots) rather than one muscle: `examples/mix-all-days.edl.json`, three shoots merged into one `media.json` with ids c1xx, c2xx, c3xx.
- `pop` and `bloom` flash the shape of the incoming shot. Avoid them into a very close shot or one with a spotter: the shape turns into a blob. Use `whip` or `zoomblur` there.
- Big words need a dark or plain wall, not a bright window, and about 0.8 s on screen.
