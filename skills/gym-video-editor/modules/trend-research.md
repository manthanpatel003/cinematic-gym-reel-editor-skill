# Trend research
Findings so far: `research/viral-reels.md` in the studio. Recheck when they are over 14 days old.

1. In the built-in browser, search Instagram with two or three words: `back day edit`, `deadlift motivation`, `men gym motivation`. Longer searches return nothing.
2. Date every reel. The search mixes years. The shortcode holds the upload time: base64 to number, shift right 23, add 1314220021721 ms.
3. Aim for 15-20, from the user's country and international, matching this user's direction: cinematic, motivational, truths of men. No tutorials.
4. Record creator, URL, date checked, length, format, likes and shares, why it may work, what to adapt. Look at the first 3 seconds frame by frame, muted.
5. Search shows winners only. Write "may work because", never "works because".
6. Adapt the structure. Never copy footage, wording, or a creator's signature line.
7. Saving to collections is a change to the account: only when asked. Save only; never like, follow, comment or message.

## Methods that worked
- **Search:** `instagram.com/explore/search/keyword/?q=deadlift%20edit`. Collect the shortcodes from the grid, date each one, keep only the asked window ("last week" = 7 days).
- **Likes:** the grid shows none. `fetch('/reel/CODE/')` in the page and read `meta[name=description]`. About one a second, in batches under 38 s.
- **How fast it is cut:** on the reel page mute and pause the video, step through the first 24 s at 6 frames a second on a small canvas, count big frame changes, and draw 16 frames on one canvas to look at. Then step 16 frames through one second of a burst: a high count is often one locked shot with zoom punches, stutter or a glitch, not many shots.
- **Saving:** open `/p/CODE/`, press Save. Then Saved > New Collection > name > Next > tick the reels > Done. Reload the collection and read the codes back.
- **"Trending" needs evidence:** give the upload date and the like count with the date read. If fast-cut reels with big numbers are rare in the window, say so instead of padding the list.
- Add every studied technique to `references/style-library.md` with its number, and mark what it needs filmed.
