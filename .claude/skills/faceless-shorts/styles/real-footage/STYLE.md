# Real Footage (`real-footage`)

Real HD stock video (and the odd photo) from Pixabay (or Pexels), one shot per narration line, cut on the voice with short
crossfades, a slow push-in on every shot, a warm cinematic grade, bold English captions (one highlighted word) and the
channel branding from `brand/brand.yaml` (watermark, Telugu hook badge, end card with logo, name, handle, Subscribe). Telugu narration (section 2b of SKILL.md). 30-45 s · 9:16.
Best for history, places, nature, animals, space, everyday science. Weaker for the inside of the body (use the most
concrete outside picture: a person eating, a doctor, a microscope) and for abstract ideas.

## Pipeline (in the project folder)
```
SKILL/scripts/py SKILL/scripts/voice_te.py .        # Telugu voice + line times + English subtitle words
SKILL/scripts/py tools/footage.py .                 # one stock clip per line -> data/clips/, data/footage.json
SKILL/scripts/py tools/build.py cues .              # whoosh on every cut -> data/cues.json
SKILL/scripts/py tools/mix.py .                     # voice + music bed + whooshes -> data/mix.wav
SKILL/scripts/py tools/build.py video renders/draft.mp4 . --draft
SKILL/scripts/py tools/build.py sheet renders/draft.mp4 review/all.jpg 1   # LOOK at it
SKILL/scripts/py tools/footage.py . --only 3 7      # re-pick bad shots after changing their "search"
SKILL/scripts/py tools/build.py video <final.mp4> .
```
No Chrome, no `capture.mjs`, no `shots.js` in this style. Needs `PIXABAY_API_KEY` (free; or `PEXELS_API_KEY`) in the environment. Pixabay has no vertical filter for videos:
horizontal clips are centre-cropped, so pick searches whose subject sits in the middle of the frame.

## script.json (on top of the Telugu fields)
- `"search"` per line: 2-4 concrete English words for what the viewer should SEE, or a list tried in order
  (`["taj mahal aerial", "taj mahal"]`). Think like a stock-footage search: things, places, actions, light. Not
  abstract words ("grief" → "sad man window rain"; "history" → "old fort india"). Never people's names: stock
  sites have no Shah Jahan; show the place, an object, hands, silhouettes.
- `"photo": true` for a line where a still is better (a texture, a map-like overview) or no video exists.
- `"fallback_search"`: one safe query for the topic, tried after a line's own queries.
- `"grade"`: `warm` (default) · `cool` (night, space, mystery) · `none`.
- Branding (handle, colours, watermark, logo, end card) is not set in script.json: it comes from `brand/brand.yaml`.

## Look rules
- One shot per line; a long line (over ~4 s) may be split into two lines so the picture changes every 1.5-4 s.
- First shot = the most striking picture of the topic (it's the thumbnail and the hook).
- Last line is the follow call (spoken Telugu) over a beautiful wide shot; the end card appears in the last 2.6 s.
- Captions: 1-3 words, exactly one `*yellow` word, numbers as digits in captions ("1,000 *ELEPHANTS").
- Stock clips can contain logos, brand names or recognisable faces of private people in close-up: avoid those
  shots. Never use a clip that shows something false for the line (wrong country, wrong animal, modern things in a
  "1631" line when it matters: prefer the monument itself, candles, hands, landscapes).

## QA (look at the contact sheet)
For every frame: does the picture match what is being said? Is any shot ugly, blurry, watermarked, off-topic,
repeated, or showing text in another language? Is the caption readable over it? Fix by changing that line's
`search` (or `photo`) and re-running `footage.py . --only <i>`, then rebuild. Tell what you replaced.

## Credits
Pixabay and Pexels content is free for commercial use. Put `Footage: Pixabay` (or Pexels, as `footage.json` says) in
the description; authors are listed in `data/footage.json`.

- Doodles: the same optional `"doodle"` field per line as ai-animation (an emoji or a hand-drawn icon name) works here too.
