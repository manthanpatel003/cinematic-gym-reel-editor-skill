# Timing to a song

Beat = 60 / BPM. Every shot is a whole number of `beats`; `build` works out the end.

1. Put the hardest point of each rep on a beat: `in = hit - n * beat` with n = 1 (n = 2 for slow songs' long shots). `gvs preview NAME` prints the beat each `hit` lands on; aim within 0.1.
2. Start each lift at full stretch and end it back near the start. One full rep takes about 1.3 s for rows, 1.5 s for pulldowns, 3 s for a grinding squat. Never cut before lockout.
3. Fast song (150-170): 4 beats per rep, 1 beat per jump cut. Slow song (90-100): 2 beats per rep, 4 for two reps.
4. Drop after 8 beats (slow) or 16-18 (fast): 5-7 s in.

**Songs used:** Somewhere I Belong, 162 BPM, leg day, drop 5.9 s. Back In Black, about 94 BPM by listing (played without a click, may drift), back day, start on the riff's first hit, drop 5.1 s. The user rejected Somewhere I Belong for back day: ask for the song per reel, never carry one over.

**Without the track file** cuts follow the listed tempo only. Say plainly that it was not tested against the song. For an exact match ask the user to save a reel that uses the part they want, then run `gvs music` on it for timing only: never reuse its audio.
