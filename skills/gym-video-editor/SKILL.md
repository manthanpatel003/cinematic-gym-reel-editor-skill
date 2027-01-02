---
name: gym-video-editor
description: "Edits the user's gym and workout footage into finished Instagram reels in their approved style: dark cinematic leg-day colours, wide or vertical, white-silhouette mask flashes, hoodie jump cuts, full reps timed to a song. Finds the best reps, grades, renders, checks and copies to the phone. Also plans the content: hooks, captions, songs, trend research, colour looks, reel analysis and a full publishing package. Use for /gym-video-editor, 'give me hooks', 'which song', 'compare colour looks', 'analyse my reel', 'publishing package', 'edit my gym video', 'make a gym reel', 'back day / leg day reel', 'same colours as leg day', 'flash effect', 'workout edit', a caption for a gym reel, 'show me your collection', 'what can you make', 'style menu', 'which effects do you have', or when gym clips are handed over."
---

# Gym video editor

Studio: `~/Movies/GymVideoStudio`. Command: `G=~/Movies/GymVideoStudio/gvs` (`$G -h`).
Same folder on macOS, Windows and Linux. In Windows PowerShell use `gvs.cmd`; in Git Bash use `gvs`. Cutouts use Apple Vision on a Mac and MediaPipe elsewhere: MediaPipe needs most of the body in frame and leaves out held weights, so on cropped or close shots put words in `front`.
It drives the `video-studio` plugin engine. Don't rebuild what that does.

## Direction
They are not a teacher. Reels are cinematic, motivational, or a hard truth about being a man, shown over real lifts. No tutorials or tips.

**Main format for reach:** 6-8 s, one original line about a daily gym struggle or joke in the viewer's own language (for India: Hinglish), big readable text, a bright clear lift. How to build it: `modules/hook-generation.md`. Mix: mostly this, about one dark cinematic reel a week, until the user's own numbers say otherwise. Their request for a given reel always wins.

## The style library
`references/style-library.md` lists every style, effect, look and reel shape, numbered, each marked Tool, Recipe or Film it, with the footage it needs and a list of what can't be done. On "show me your collection", "what can you make", "menu" or "options": show it (and the picture menu from `scripts/menu.py` if built), and let them pick numbers. Plan every reel from it, and add a row the day something new is learned.

## Modules: read the one the task needs
| Ask | File |
|---|---|
| How is my account doing | `modules/instagram-growth.md` |
| What is working in fitness now | `modules/trend-research.md` |
| Songs, sound effects | `modules/audio-discovery.md` |
| Hooks, first seconds, shape of a reel | `modules/hook-generation.md` |
| Captions, hashtags, pinned comment | `modules/caption-generation.md` |
| Colour looks and comparison | `modules/advanced-color-grading.md` |
| Study one reel | `modules/reel-analysis.md` |
| Record numbers, find patterns | `modules/performance-learning.md` |

## What this user likes
- **Colour:** the leg-day grade, "perfect". It is the default. Details and exposure values: `references/look.md`.
- **Reference reel:** `examples/backday-mask-flash.edl.json`, vertical, 25 s. They called it perfect. Start from its flashes, pace and colour. They did not like the wide leg-style back day.
- **Length:** 6-8 s for the one-line format above, 11-13 s for a lift or cinematic reel. Longer only when asked; check `instagram-insights` for this account's best length.
- **Favourite look: hard sun on the body.** A beam of daylight across the shirt, arm and face, everything else near black. Look for these shots first and use them for the hook and the ending. Details: `references/look.md`.
- **Text:** big words behind and in front of the body, loved: `references/depth-text.md`.
- **Black theme, small thin text, no cutouts:** `references/black-look.md`. For quote and truth reels.
- **Change the effects from reel to reel:** `references/new-effects.md`. The Edits app has more: `references/edits-app.md`. One-tap presets look cheap; copy techniques from big edits instead: `references/viral-gym-edits.md`. Fast cuts on one lift shot (zoom punch, stutter, block glitch, negative hit, black gap, weight label): `references/fast-cuts.md`.
- **Flash:** white body silhouettes, not plain white frames: `references/mask-flash.md`. Fast songs only. Soft songs get soft cuts and words tied to the song's mood: end of `references/depth-text.md`.
- **Blink, whip, zoom blur, trails, and following a song's drop:** `references/moves.md`.
- **Short styles for India:** `references/india-short-styles.md`.
- **Sound:** real gym sound only. No added thuds, risers, drops or clanks unless asked.
- **Music:** pick the song and put it in for them with the Edits app: `modules/audio-discovery.md`. Choose for reach in the user's country; nothing cringe, and no love songs on gym edits unless asked. Check what the song is about first. Trend started within a week, best 1-2 days. Timing: `references/timing.md`.
- **Shots:** face and equipment both visible, the hoodie walk, warm-up and jumps as the build-up, poses near the end, walking out into the light as the ending.
- **Never play or open the video on their Mac.** Send it as an attachment and offer to copy it to the phone.
- **Length and timing:** read the `instagram-insights` skill before planning.
- Short answers. Don't ask what the clips or this file already answer.
- `config/profile.json` holds newer feedback. Read it first; the user's latest words win over this file.

Finished edits to copy from: `examples/legday-wide.edl.json`, `examples/backday-mask-flash.edl.json`.

## Rules that never bend
- Originals are read-only. Work only inside the studio folder.
- Footage stays on this Mac. Viewing frames sends those images to Claude: check `privacy.claude_may_view_frames` (`true` = go on, `null` = ask once and store it, `false` = measurements only, and say so).
- Never reshape the body, fake weight or reps, or speed up a rep.
- Saved reels are references for colour, effect and timing only. Never reuse their footage or audio.
- Never download copyrighted music. Never call a song trending without a dated source.
- Never publish. Ask before paid services or large downloads.

## Workflow
1. **Collect.** From the phone: `adb devices`, then copy only the folder and dates they name (`/sdcard/DCIM/Camera`). Downloaded references are in `/sdcard/Movies/Instagram` and `/sdcard/Download`; put them in `input/references/`. File copy and listing only: no taps or swipes. "Refer the file I just downloaded" means the newest one there.
2. **Ingest.** `$G doctor`, `$G ingest NAME /path/to/clips`. Run it in the background, one job at a time (8 GB RAM). `$G analyze NAME` is slow and optional: watching the sheets in `working/thumbnails/NAME/` is faster and better for up to about 30 clips.
3. **Study references** the user points to. Pull frames, then measure. For an effect, view it frame by frame before building anything: guessing "flash" wrong cost a full round.
4. **Find moments.** `$G strip NAME c05:12:2.4:5 c14:82:3:6` gives timed frames (clip:start:seconds:fps) in `strip.png`. Note the start, hardest point and end of each rep. Skip frames where someone walks in front.
5. **Song and shape.** Pick the song yourself by the music rule. Vertical unless they ask for wide.
6. **Write `reports/NAME/edl.json`.** Start from an example, or `$G draft NAME --bpm N --instagram "Title - Artist" [--wide] [--mask-flash]` after `analyze`. Draft picks are only a start.
   - Order: striking hook, already moving, then build-up, drop, lifts, tired face, poses, ending.
   - No two near-identical neighbours. At least one full rep per exercise.
   - Shot fields: `clip in hit beats cx cy tight zoom punch enter pulse text cutout volume grade why`. Never write `out`.
   - `hit`, `pulse` and `punch.at` are source seconds. Top level `size` is `[1920,1080]` or `[1080,1920]`.
7. **Preview.** `$G preview NAME`, view `preview.png`: heads and plates in frame, exposure even, hits on beats. Fix here; a render takes 2-4 minutes, this takes seconds.
8. **Build and check.** `$G build NAME`, then `$G qc NAME`, then `$G flashes NAME`. View the QC sheets and `flashes.png`. A fail is fixed, never explained away or loosened.
   - Expected warnings: crushed shadows (dark look), loudness about -20 (no music in the file), skin list on warm shots. Look at the frames before calling them fine.
9. **Deliver.** `$G review NAME --notes "what was seen"`, send the newest `output/review/NAME_vNN.mp4` as an attachment. Over 30 MB it shows only in the desktop app: say so. On a yes, `adb push` to `/sdcard/Movies/<clear-name>.mp4` under a new name, compare `md5sum`, and trigger the media scan.
   - Play one short system sound (Mac: `afplay /System/Library/Sounds/Glass.aiff`; Windows PowerShell: `[console]::beep(880,200)`; Linux: `paplay` with a system sound) when the reel is done, then ask once for the posting time, 9 AM by default.
10. **Publishing package.** Fill `reports/NAME/package.json`, then `$G package NAME`. It refuses missing parts, stale phrases, undated songs and unsourced weights. Send the best combination, not all of it.
11. **After they approve:** `$G approve NAME` for the final and reports, `$G feedback NAME "their words"`.

## Tell the user, every time
- Where the drop is in seconds and how to line the song up with it.
- That it was checked as still frames and measured sound, not watched in motion or heard, and whether the song was matched by measurement.
- Who else is recognisable (spotter, bystanders), so they can check before posting.

**Caption asks:** follow the caption rule in `instagram-insights` (hook, story, share line, 5 small hashtags), in one copy block. **Location:** the gym's own tag, or the city if the account is public and they train at fixed times.

## Song suggestions
Follow `modules/audio-discovery.md`. Search the current month first. Give three picks at most with how each changes the edit, and say if the choice is on fit only. Business accounts have a smaller Instagram library.

## Pitfalls already paid for
- Phone clips carry rotation tags: check that proxies are upright.
- Two projects from the same clips: copy `media.json` with the new `project` name and link `working/proxies/NEW` to the old folder.
- `size` must reach every stage. After any change to `build.py`, check the resolution of `assembled.mp4` and the final file.
- Previewing a look needs frames in 0-1 floats; bytes come out as a negative.
- Clips must cover the shot plus a quarter second on both sides.
- Added sound effects once pushed the peak above 0 dB. With real sound only, -20 LUFS and -3 dB peak are safe.
- `adb` drops when the phone locks or is unplugged: wait a few seconds, then ask.

## Limits
- Full list of what can't be done, and what won't: end of `references/style-library.md`. Say a limit plainly before promising a style.
- HDR clips are refused: this FFmpeg build cannot convert them properly.
- `$G selftest` runs the whole pipeline on generated footage. Run it after changing the studio, the plugin or FFmpeg.
