# Colour grading
**The user called the leg-day look "perfect". `gym-moody` stays the default and its profile is never edited.** Other looks are options they choose after seeing them.

## Steps
1. `$G compare NAME` puts the original, the current look and the others side by side on real frames, with measured numbers. `--looks a b c`, `--shots 4`, `--clips` for 2-second silent previews.
2. View `reports/NAME/colour/comparison.jpg`. Check skin first, then the face, then blacks around dark clothes and plates.
3. Send the image. Recommend one, say why, give the main settings. Let them compare before a full render.
4. After their pick set `"grade": {"look": "NAME", "intensity": 1}` in `edl.json`, and per-shot `exposure` to even the shots out. Build.

| Look | For |
|---|---|
| gym-moody | Approved default |
| dark-cinematic | Heavy, serious lifts |
| hollywood-fitness | Warm skin, soft highlights, hero shots |
| teal-warm-skin | Cool room, natural skin |
| clean-premium | Bright, collab with the gym |
| gritty-documentary | Fails, raw effort |
| high-energy | Fast songs |
| iron-steel | Cold metal, made for this gym |
| green-sun | Dark room, hard sun on the body: olive shadows, warm skin. Use with `"protect_skin": false` |
| green-cinema | The same idea for an evenly lit gym |

## Tools
- Profiles: `config/color-profiles/NAME.json`. Fields: `exposure temp tint lift gamma gain luma_curve curve_sat red_curve green_curve blue_curve hue_vs_hue hue_vs_sat hue_vs_luma luma_vs_sat saturation skin shadow_tint highlight_tint rolloff black`. A changed profile rebuilds its LUT in `assets/lut/`.
- Finish, in the profile: `local_contrast halation bloom grain vignette sharpen`. All mild. Use what the shot needs, not everything.
- Light behind the athlete: `"background": {"exposure": -0.35, "saturation": 0.8, "feather": 40}` on the plan or one shot. It tracks the person and only darkens what is behind. Slower. Look for a glow around the body and for flicker.
- New look: copy a profile, new name, run compare. Keep a grey ramp rising and skin believable.

## Never
- Reshape the body, or paint light onto muscles to fake size.
- Turn clothes a new colour. An early teal look made blue joggers green; hue shifts near 220-245 stay small.
- Smooth skin, or push it orange.
