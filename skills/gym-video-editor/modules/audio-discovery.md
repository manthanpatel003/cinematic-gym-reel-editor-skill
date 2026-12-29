# Audio discovery
1. `$G songs` lists every song with dated reel counts. Counts over 7 days old must be redone.
2. Take songs from recent reels in the same style. Open `instagram.com/reels/audio/ID/`: it shows the exact reel count. Save it: `$G song LINK "Title" "Artist" 15K --fit "..."`.
3. **Rising** needs two counts on different days. With one count, say how many of its top 12 reels are under 14 days old, and call that "in use now", not "trending".
4. Crowding: under 50K reels open, 200K+ crowded, 1M+ very crowded. A crowded song can still fit; say so.
5. Give at least 5 when the evidence allows, ranked by fit with the edit, recent use, crowding, then availability. Say which second of the video the drop should land on.
6. Availability was seen on the user's own account on the web. The phone app can differ, and a business account has fewer songs: they check in the app before posting.
7. Never download or rip songs. Add them with the Edits app, below.

## What they accept
- International, no Hindi or film songs, no single-country language: it narrows who the reel is shown to. Instrumental or English is safest.
- Trend started in the last 1-2 days, 7 at most. Evidence: dates of the top reels on the audio page. Post date from a shortcode: base64 id, `(id >> 23) + 1314220021721` ms. Say plainly when the evidence is weaker than that.
- An arrow next to a song in Edits means Instagram marks it as rising. Check its release date: old songs get it too.

## Put the song in with Edits (Mac, computer use in the background)
1. Audio, search, select the song, press Pause at once (it auto-plays), Add to timeline.
2. Edits starts the song at its own suggested section. Pull the left edge out to see the whole song, and match the start to the section the cuts were timed to.
3. File > Import Media (it opens folders in its sidebar only, so put a temporary copy in Documents). Playhead to 0, add the video.
4. Trim with Timeline > Forward 10 Frames / 1 Frame, Trim Start, Trim End. Gym sound at about -14 dB.
5. Song must be under 60 s or the saved file has no music. File > Export Project saves to the Mac. Never press Share.
   Edits exports 2K HDR by default. In its quality menu pick FHD and SDR, or keep the studio picture and copy only the soundtrack from the export onto it.
6. Measure the exported file against the cut times before delivery.

## Sound effects
Off by default: this user wants real gym sound only. Real clanks from their own clips come first (`volume` on the shot).
If they ask for effects: `assets/sound-effects/index.json` has 14 by category, made on this Mac.

| Source | Rule |
|---|---|
| [Pixabay](https://pixabay.com/sound-effects/) | No credit needed. Not to be passed on as plain files. |
| [Freesound](https://freesound.org/) | Pick CC0. CC-BY needs credit. BY-NC is not for earning content. |
| [Sonniss GDC](https://sonniss.com/gameaudiogdc) | Allowed in monetised videos, no credit. Not to be passed on, not for AI training. Very large download. |
| Mixkit | Licence text could not be read on 29 Dec 2026. Check before use. |

Ask before any download. Put the source, licence and date in `index.json`.
