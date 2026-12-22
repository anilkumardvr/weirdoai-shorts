# AI Animation (`ai-animation`)

Every narration line gets its own AI-drawn scene in one consistent **3D animated-film look** (Pixar/DreamWorks-like
stills), brought to life with eased camera moves (push-in, pull-out, tilt, pan, drift), crossfades, a warm grade, bold
English captions (one highlighted word) and the channel branding from `brand/brand.yaml` (copied from the repo's
`config/brand.yaml` by new_video.sh): brand-colour captions, the watermark, a Telugu hook badge and the end card
(logo, channel name, handle, Subscribe).
Telugu narration (SKILL.md section 2b). 30-45 s · 9:16. Works for ANY topic: history, body, space, animals, what-ifs.

## Pipeline (in the project folder)
```
SKILL/scripts/py SKILL/scripts/voice_te.py . --estimate      # preview timing (free)
SKILL/scripts/py tools/scenes.py . --cost                     # image count and rough cost
SKILL/scripts/py tools/scenes.py .                            # FIRST: one AI scene per line (free; stop here if the daily limit is hit) -> data/clips/, data/footage.json
SKILL/scripts/py SKILL/scripts/voice_te.py .                  # Telugu voice (once, text locked; only after the scenes are drawn)
SKILL/scripts/py tools/build.py cues .  &&  SKILL/scripts/py tools/mix.py .
SKILL/scripts/py tools/build.py video renders/draft.mp4 . --draft
SKILL/scripts/py tools/build.py sheet renders/draft.mp4 review/all.jpg 1     # LOOK at it
SKILL/scripts/py tools/scenes.py . --only 3 7                 # re-draw bad scenes after fixing their "scene"
SKILL/scripts/py tools/build.py video <final.mp4> .
```
No Chrome, no capture.mjs, no shots.js. Images come from Cloudflare Workers AI (Flux 1 Schnell, free daily allowance,
needs `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN`) or fal.ai (`FAL_KEY`, paid). Cloudflare draws square images that
are centre-cropped to 9:16, so keep the subject in the middle of every scene. Fix the prompt first, then re-draw only
the lines that need it, at most twice per line.

## script.json (on top of the Telugu fields)
- `"doodle"` per line (optional, most lines): a small doodle that pops up beside the caption and bobs gently, like
  the hand-drawn icons in popular explainer reels. Either ONE emoji that fits the line ("🚀", "💡", "🐘", "🤯") or a
  hand-drawn icon name: `question`, `exclaim`, `arrow`, `arrow-down`, `star`, `sparkle`, `heart`, `circle`,
  `underline`, `bulb`, `spiral`, `bubble`, `lines`; or a list of two (`["💡", "arrow"]`). Use the `question` icon on the
  line that opens the loop and `bulb` or `exclaim` where it is answered. Skip it on the subscribe line. Available emoji
  are the PNG files in `brand/doodles/emoji/` (named by code point); a missing one is skipped with a note.
- `"scene"` per line: ONE clear picture, written like a film shot: subject + action + place + camera angle + light +
  mood. Concrete and visual ("old Shah Jahan looking through an arched stone window at the distant Taj Mahal at dusk,
  over-the-shoulder shot"), never abstract ("his sadness"). No text, signs or numbers in the picture: the captions
  carry words. Show people as stylised animated characters.
- `"characters"`: a fixed look for each recurring character (age, hair, clothes, one colour accent). It is pasted
  into every scene that names the character, so name them exactly the same way in every `scene`.
- `"move"` per line (optional): `in` · `out` · `up` · `down` · `left` · `right` · `drift`. Default: they rotate. Use
  `in` for reveals and emotion, `up` for tall things, `left`/`right` for journeys and crowds, `out` for endings.
- `"art_style"` (optional): one sentence used for every scene. Default: 3D animated feature-film still. Keep the
  channel's look the same across videos unless the user asks for a different style.
- `"image_model"` (optional, fal only): fal model id, default `fal-ai/flux/dev`.

## Look rules
- Shot 1 is the hook and the thumbnail: the most striking, colourful picture of the topic, subject centred.
- One scene per line; a line over ~4 s may be split into two lines so the picture changes every 1.5-4 s.
- Leave the bottom third calm (sky, floor, water): the captions sit there.
- Last line = the spoken follow call over a warm, celebratory closing scene; the end card appears by itself.
- Health/body topics: friendly, clean, non-scary visuals (no blood, no gore, no realistic organs); cutaway cartoon
  diagrams are fine.

## QA (look at the contact sheet)
For every frame: does the picture match what is said? Same character looks the same? Any garbled text, extra
fingers, melted faces, wrong era (modern things in a 1631 scene), or anything creepy? Is the caption readable?
Fix the `scene` (more concrete, fewer things in it) and re-draw that line with `--only`. Say what you re-drew.

## Credits
AI-generated images: add "Visuals: AI-generated" to the description (YouTube may also ask to label altered or
synthetic content when it looks realistic; this cartoon style usually doesn't need it).
