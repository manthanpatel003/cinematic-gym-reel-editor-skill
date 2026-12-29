---
name: gym-video-editor
description: "Edits the user's gym and workout footage into finished Instagram reels in their approved style: dark cinematic leg-day colours, wide or vertical, white-silhouette mask flashes, hoodie jump cuts, full reps timed to a song. Finds the best reps, grades, renders, checks and copies to the phone. Also plans the content: hooks, captions, songs, trend research, colour looks, reel analysis and a full publishing package. Use for /gym-video-editor, 'give me hooks', 'which song', 'compare colour looks', 'analyse my reel', 'publishing package', 'edit my gym video', 'make a gym reel', 'back day / leg day reel', 'same colours as leg day', 'flash effect', 'workout edit', a caption for a gym reel, or when gym clips are handed over."
---

# Gym video editor

Studio: `~/Movies/GymVideoStudio`. Command: `G=~/Movies/GymVideoStudio/gvs` (`$G -h`).
It drives the `video-studio` plugin engine. Don't rebuild what that does.

## Direction
They are not a teacher. Reels are cinematic, motivational, or a hard truth about being a man, shown over real lifts. No tutorials or tips.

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
- **Length:** they asked for about 50 s when a lot was filmed that day; 25 s is the reference length. Say that shorter reels reached more new people, then do what they choose.
- **Favourite look: hard sun on the body.** A beam of daylight across the shirt, arm and face, everything else near black. Look for these shots first and use them for the hook and the ending. Details: `references/look.md`.
- **Text:** big words behind and in front of the body, loved: `references/depth-text.md`.
- **Flash:** white body silhouettes, not plain white frames: `references/mask-flash.md`.
- **Sound:** real gym sound only. No added thuds, risers, drops or clanks unless asked.
- **Music:** pick the song and put it in for them with the Edits app: `modules/audio-discovery.md`. International only: no Hindi, film or other one-country songs, nothing cringe. Trend started within a week, best 1-2 days. Timing: `references/timing.md`.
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
   - Play one short system sound (`afplay /System/Library/Sounds/Glass.aiff`) when the reel is done, then ask once for the posting time, 9 AM by default.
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
- HDR clips are refused: this FFmpeg build cannot convert them properly.
- `$G selftest` runs the whole pipeline on generated footage. Run it after changing the studio, the plugin or FFmpeg.
