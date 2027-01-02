# Style library: what can be edited and what can't

The user's "collection". When they say "show me your collection", "what can you make", "menu", "styles" or "options":
1. Send the picture menu if there is one (`scripts/menu.py` builds it from `config/style-menu.json`; copy `style-menu.example.json` and point the tiles at their own finished reels).
2. List the groups below as number and name only, the ones they liked first.
3. They can pick numbers. A reel takes one text style, one or two cut styles, one look, one shape. If they don't pick, choose for them, vary from the last reel, and say which numbers you used. Then songs and story first.

**Status:** Tool = a script in this studio does it. Recipe = described here, built by hand per reel. Film it = works only if filmed a certain way. Keep a "verdict" note per number in `config/profile.json` as the user judges them. Never reuse or renumber a number; add new rows at the end of a group.

## Text
| # | Style | Status | Needs | How |
|---|---|---|---|---|
| 1 | Big words behind and in front of the body | Tool | Medium or wide shot, plain or dark wall | `depth-text.md` |
| 2 | Big red outline words: solid behind the body, outline across it | Recipe | Whole person in frame | Heavy capitals, about 94% of the width, cut-out per frame |
| 3 | One word per beat, white then red, behind the body | Recipe | Dark wall, a line that means something | `viral-gym-edits.md` |
| 4 | One small thin serif line | Tool | Dark shot | `black-look.md`; hard to read on a phone, use with care |
| 5 | Soft words lit like the scene | Tool | Soft song | `depth-text.md`, soft part |
| 6 | One big line in the viewer's own language, first frame to last | Tool | Bright clear lift | `modules/hook-generation.md` |
| 7 | Weight or day label on the lift | Tool | The real weight | `fast-cuts.md` labels |
| 8 | Series title card | Tool | A series they commit to | `fast-cuts.md` labels |
| 9 | Serif word by word, one key word in red, near-black gym | Recipe | Dark gym shot | As 3, in front of the body |
| 10 | Handwriting dialogue, two voices | Recipe | A story told only by text | A handwriting font |
| 11 | Words that grow from the hand | Film it | Hand push filmed for it, still camera | |
| 12 | Cover with words behind the body | Recipe | Pose frame, eyes open | Words off the face, inside the middle 3:4 of the frame |
| 58 | Fixed block of serif text, pale yellow, over one locked take | Tool | One take, dark background behind the words | `scripts/captiontext.py` |

## Flashes and cuts
| # | Style | Status | Needs | How |
|---|---|---|---|---|
| 13 | White body flash | Tool | Fast song, one clear body | `mask-flash.md` |
| 14 | Jump cuts on one locked shot | Tool | Tripod, walking to the phone | `mask-flash.md` |
| 15 | Whip | Tool | Fast song | `moves.md` |
| 16 | Zoom blur | Tool | Fast song, into a close shot | `moves.md` |
| 17 | Blink | Tool | Soft song, a reveal | `moves.md` |
| 18 | Zoom punch on the beat | Tool | One steady lift shot | `punch` in the EDL, or `fast-cuts.md` |
| 19 | Stutter frames | Tool | A short burst, 0.3-0.5 s | `fast-cuts.md` |
| 20 | Block glitch | Tool | First half second, or into the drop | `fast-cuts.md`; block look, not a true datamosh smear |
| 21 | Negative hit | Tool | A drum hit; counts as a flash | `fast-cuts.md` |
| 22 | Dip to near black before the drop | Tool | The beat before the drop | `fast-cuts.md` `dim`; a pure black gap fails QC |
| 23 | Shake and colour split | Tool | The drop, a heavy squat | `new-effects.md` |
| 24 | Colour hit: black and white, then colour | Tool | Strong shirt colour or bare back | `new-effects.md` |
| 25 | Sun sweep | Tool | Into a sun-lit shot | `new-effects.md` |
| 26 | Window: next shot inside the body | Tool | Still pose out, bright shot in | `new-effects.md` |
| 27 | Outline freeze | Tool | Solo shot, hardest point of a rep | `new-effects.md` |
| 28 | Three strips | Tool | Three lifts | `new-effects.md` |
| 29 | Trails | Tool | One fast rep, dark wall | `moves.md` echo; easy to miss |

## Locked-camera tricks (tripod, phone never moves)
| # | Style | Status | Needs | How |
|---|---|---|---|---|
| 30 | Vanish, or appear in the empty gym | Recipe | 2-3 s of empty gym in the same clip | `viral-gym-edits.md` |
| 31 | Walk-away clone | Recipe | Same, plus walking out of the set | `viral-gym-edits.md` |
| 32 | Two of them loading both sides | Recipe | Work on each side in turn, same clip | Join the two moments along a soft line between the bodies |
| 33 | Split start, two halves | Recipe | Phone setup clip and plate clip | Two halves of a wide frame, five cuts in eight beats |
| 34 | Same pose, gym changes behind | Film it | The same pose held in 3-4 places | Align by body cut-out |
| 35 | Lens-cover or plate wipe | Film it | Cover the lens to end one clip, uncover to start the next | Cut inside the dark frames |
| 36 | Each rep from a new angle | Recipe | One lift filmed from 3-4 angles | Cut at the same point of the rep |

## Looks
| # | Style | Status | Needs | How |
|---|---|---|---|---|
| 37 | Dark moody grade | Tool | Nothing special | `look.md` |
| 38 | Sun on the body | Tool | A real beam from a door or window | `look.md` |
| 39 | Black look | Tool | Dark corner | `black-look.md` |
| 40 | Wide film frame | Tool | Landscape clips | `look.md` framing |
| 41 | Dark warehouse, lights left hot | Tool | Expose for the lights when filming | Moody grade, exposure per shot |
| 42 | Seven other looks | Tool | A compare sheet first | `modules/advanced-color-grading.md` |
| 43 | Skin lift after a dark grade | Recipe | Skin too dark | Lift by colour range only, never lighter than the original |
| 44 | Two worlds, two colours | Recipe | Warm home clip and cold gym clip | Two grades in one reel |
| 45 | Slow motion | Film it | Filmed at 60 fps or more | Half speed stays sharp; 30 fps clips don't |
| 59 | Green cinema: olive room, black floor, warm skin | Tool | Sun on the body (`green-sun`) or an evenly lit gym (`green-cinema`) | both looks with `"protect_skin": false` |

## Shapes of a reel
| # | Shape | Needs |
|---|---|---|
| 46 | One line, 6-8 s | One bright lift |
| 47 | Fast lift cut with a drop, 11-13 s | 6-10 strong moments |
| 48 | One heavy lift, one shot, label and punches, 11-13 s (the whole lift decides) | Tripod, whole lift, real weight |
| 49 | Glitch line, then the lift | One line, one strong lift |
| 50 | Fail, then the lift | A real miss and a real make |
| 51 | Weight ladder | Each weight from the same angle |
| 52 | Home to gym story | Clips from home, the way, the gym |
| 53 | Question then silence, setup then answer, one hard rep | 1-4 dark shots; `india-short-styles.md` |
| 54 | Mix of all days | Three or more shoots |
| 55 | Comedy, plain cuts | People passing, a walk-out |
| 56 | Group PR battle with labels | Friends filmed, and their OK to post |
| 57 | Daily series | Posting every day |

## Filming for these
- Landscape, SDR, 30 fps, shutter near 1/50 or 1/60 to match the mains lights. Both wide and vertical can be cut from it.
- Tripod shots: knee to chest height, 3-4 m back, and 3 s of empty gym at both ends (30, 31, 14, 18, 48 all live on this clip). Never touch the phone during the clip.
- In a dark gym keep the face toward the brightest door or window. A black face can't be fixed.
- Close-ups of 3-5 s for stutter bursts (19): hands, chalk, plates, belt, shoes, face.

## What can't be done, or won't be
**Can't with these tools**
- Watch a reel in motion or hear it. Checks are still frames and measured sound; say so.
- HDR clips. Film in SDR.
- Put a licensed song into the file. Time the cut to the song; the user adds it in the Edits app or in Instagram.
- Smooth slow motion from 30 fps clips.
- Real camera moves: orbit, fly-through, parallax. Only push-in, punch and shake.
- Vanish, clone or twins from a handheld clip.
- Text that sticks to a moving camera.
- Remove a bystander from a moving shot. Crop, or use an empty frame on a tripod clip.
- Clean cut-outs when two bodies touch, or of thin hair far away.
- A true datamosh smear.
- AI-made footage, backgrounds or faces.

**Won't**
- Speed up a rep, reshape the body, fake a weight or a rep count.
- Paint a beam, haze or flare onto a flat-lit shot as if it were real light. Sun sweep (25) is a transition on the cut, not light in the scene.
- Added thuds, risers or clanks unless asked: real gym sound first.
- Copy another creator's footage, line or audio. Saved reels are references only.
- Publish, message, like, comment or follow. Saving to a collection only when asked.
