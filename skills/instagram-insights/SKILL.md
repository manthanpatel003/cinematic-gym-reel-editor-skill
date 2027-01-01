---
name: instagram-insights
description: "Knows the user's own Instagram numbers: which reels reached new people, best length, active hours, weak spots. Use before planning, cutting, captioning or timing any of their reels, and for 'when should I post', 'what worked', 'why did this reel flop', 'check my insights', 'caption and hashtags', or to refresh the numbers after a new post."
---

# Instagram insights

Account: `YOUR_ACCOUNT`. Numbers and history: `data.md`. Read it first and say how old it is.

## Using it
- Give one clear recommendation, then the number behind it.
- These are patterns from a small sample, not proof. Never promise reach.
- Judge a reel by views from non-followers first, then shares, saves and follows. Likes come mostly from existing followers.
- Their latest words win over this file.

## What the numbers say
Fill this in after the first refresh: best length, opening, story, weak spots, posting time.
- **Caption:** a first line that works alone, one or two lines that tell this workout's story, a reason to share or comment, then 5 small hashtags. Never invent weights or numbers; ask.

## Refreshing
Do this when data is over 2 weeks old, or a day or more after a new post, if the user wants current numbers.
1. Open `https://www.instagram.com/accounts/insights/?timeframe=30` in the built-in browser. If it asks for a login, the user signs in; never type the password or code.
2. Read views, followers, interactions. Click each weekday under "Most active times".
3. Open `/accounts/insights/content/?media_type=all&metric=views&sort_by=highest&timeframe=90&view_type=card`, then each reel for its own page (`/insights/media/ID/`). Wait 5 s per page or the numbers come back empty.
4. Length: open the reel, mute and pause it, read the first `video` element's `duration`. The page also loads other people's reels: use only the first.
5. **Read only.** No likes, comments, posts, follows, boosts or settings.
6. Add a dated section to `data.md`; keep the old ones. Update the list above only where the numbers changed.

Watch time was not on the web pages read. Ask for a screenshot of the reel's retention graph from the phone app when the question is where people leave.

## Scheduled posts
`https://www.instagram.com/scheduled_content/` lists them. Caption, location, collaborators, date and time can be edited there; the edit window shows no way to swap the video. "Share" and "Save" act for real: get a yes to the exact text first.

- Save needs a real mouse click; a scripted click can close the window without saving. Reload and read it back.
- A later date can move at most 7 days per save, and never more than 29 days from now. Earlier dates have no such limit. (Seen 1 Jan 2027.)
- Set the crop to 9:16 each time; it starts square.

## Trial reels
The website has no Trial switch. In the phone app, if the account has it: New reel > share screen > Audience > **Trial**.
- It can't be added to a reel already scheduled. Post it as a new reel, then remove the scheduled copy after the user's yes, or it goes out twice.
- Check the Threads switch first: a trial shared there is a normal reel on Threads.
- Trials go to non-followers first and usually get fewer views. Compare trials only with trials, at 24 h and 72 h.

To edit a reel, use the `gym-video-editor` skill.
