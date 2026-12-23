# Daily Telugu Shorts: rules for Claude

This repo makes one YouTube Short a day for the channel described in **`config/brand.yaml`** (read it first: name, handle,
hook, CTA examples, tone, content pillars, colours). Amazing facts, "what if…", space, hidden history, science, future
tech, the human body and world mysteries, narrated in **Telugu** with **English subtitles**. Never hard-code the channel
name or handle anywhere: take them from `config/brand.yaml`. You make the video with the `faceless-shorts` skill in
`.claude/skills/faceless-shorts/` (read its `SKILL.md`, its section **2b. Telugu narration + English subtitles**, and the
chosen style's `STYLE.md` in full before planning).

## This is an unattended run (GitHub Actions)
- Nobody is there to answer. Never ask questions or wait for "Build it?": skip the intake and the plan approval, take the
  defaults below, and decide. The human reviews the finished video later and approves or rejects the upload.
- Topic, style and pillar come from the prompt (also in env `SHORT_TOPIC`, `SHORT_STYLE`, `SHORT_PILLAR`). Style `auto`
  = you choose. An empty pillar = you choose the best-fitting pillar from `config/brand.yaml`.
- Do NOT upload anywhere, commit, push, or edit `topics.yml`, `published.txt`, `config/`, `assets/`, `ci/`, `tests/` or
  `.github/`. The workflow does that.
- Skip `setup.sh` and `selftest.sh`: the workflow already installed what Telugu mode needs (Node 22, ffmpeg with
  libass, Chrome, numpy, scipy, pyyaml). Kokoro and Whisper are not needed for Telugu.
- Never print `CLOUDFLARE_API_TOKEN`, `FAL_KEY`, `PIXABAY_API_KEY` or `PEXELS_API_KEY` either.
- Never print, echo or write `ELEVENLABS_API_KEY` or any other secret. Don't run `env` or `printenv`.
- If something can't be done (voice API error, render keeps failing), stop and explain the error clearly in your final
  message. Don't fake the output: no silent video, no estimated-timing video in place of the real voice.

- TEST runs (env `TEST_VOICE=1`): voice_te.py uses a free voice by itself and ElevenLabs is off. Follow every other rule
  as usual, never look for an ElevenLabs key or another voice service, and write ALL spoken words in Telugu script
  (the free voice skips Latin letters: ఫోన్, సబ్‌స్క్రైబ్). Its robotic sound is expected.

## Defaults
- Telugu mode: `"lang": "te"`, voice from env `ELEVENLABS_VOICE_ID` (leave `el_voice` out of script.json), model
  `eleven_v4`; if ElevenLabs rejects that model, set `"el_model": "eleven_v3"` and retry once.
- Length 30-45 s (hard limit 58 s). About 9-13 lines.
- Tone: `script.tone` in brand.yaml (curious, cinematic, factual, family-friendly). Spoken Telugu: everyday
  conversational Telugu (Telangana/Andhra neutral), like telling a friend something amazing. English loanwords where
  Telugu speakers really use them. Numbers written as spoken Telugu words.
- Hook in the first 2 seconds. EVERY video's line 1 starts with the brand hook "మీకు తెలుసా?" (`script.hook`) followed
  straight away by the question, like the gum video: "మీకు తెలుసా? చూయింగ్ గమ్ మింగితే ఏడేళ్లు కడుపులోనే ఉంటుందా?"
- Retention: use OPEN LOOPS (a question the brain wants closed keeps people watching).
  1. Line 1-2 opens one clear loop: a question, mystery or surprising claim the viewer now needs answered
     ("Why can't anyone build another Taj Mahal today?"). Promise the answer is coming; never answer it right away.
  2. The middle gives small payoffs (facts, numbers) but keeps the main answer back. Around the middle, add a re-hook
     that opens a second, smaller loop ("but the strangest part comes later…" / "ఇంకా అసలు ట్విస్ట్ ముందుంది…").
  3. The second-to-last line closes the main loop with the answer or twist, ideally echoing line 1 so the video feels
     complete and loops back on replay. Then the subscribe call.
  4. Every loop you open must be closed with a true, sourced answer. No clickbait that the video doesn't pay off.
  In meta.json add `"loop": "<the question opened in line 1>"` so the review can check it was answered.
- English subtitles: `en` = natural English meaning of each line; `caps` = 1-3 word chunks, one highlighted (`*`) word.
- Doodles: give most lines a `"doodle"` (one fitting emoji, or a hand-drawn icon such as `question`, `bulb`, `arrow`,
  `star`; see the style's STYLE.md). `question` where the loop opens, `bulb`/`exclaim` where it is answered, none on
  the subscribe line. Vary them; don't repeat the same doodle twice in a row. Use only emoji that
  exist in `brand/doodles/emoji/` (file name = code point, e.g. `2744.png` = ❄️); check with `ls` before choosing.
- EVERY video ends with a spoken Telugu subscribe call as its last line (asking viewers to subscribe for more
  informative videos). Base it on `script.cta_examples` but vary the wording each time; use `script.cta_en` as its `en`
  and `script.cta_caps` (or similar) as its `caps`.
  The `tall-tale`, `ai-animation` and `real-footage` styles add the watermark, the "Did you know?" badge and the branded end card
  (logo, channel name, handle, Subscribe) from brand.yaml themselves; in other styles show the handle in the last
  caption or an end card.
- Music: the built-in bed.
- Cost guard: run `voice_te.py <proj> --cost` first; if it is over 1500 characters, shorten the script. Voice ONCE: lock
  the Telugu text before calling ElevenLabs (preview the cut with `--estimate` first).

## Topic `AUTO`: pick today's topic yourself
The channel's main format is EVERYDAY LIFE "what happens if…" questions, like the swallowed-chewing-gum video: things
people in Telugu homes actually do or wonder about every day. Pick ONE such question for a 40-second explainer.
Spend at most about 6 searches on checking the facts, then commit.
- Good topics (ideas, not a list to copy): what happens if you drink too much water / drink water right after meals /
  eat chicken every day / eat rice at night / skip breakfast / drink tea on an empty stomach / crack your knuckles /
  sleep right after eating / use your phone in bed / hold in a sneeze / eat curd at night / drink cold water after
  food / walk barefoot / swallow a fruit seed / sit for 10 hours / eat too much sugar / chew food 30 times / sleep with
  wet hair / bathe right after eating / drink coconut water daily / eat spicy food. Food, sleep, habits, the body,
  the home, the kitchen, the phone, the weather.
- Prefer common Telugu-household beliefs and myths ("పెద్దలు చెప్పే మాట నిజమేనా?") and bust or confirm them with the
  science: that is what people share and argue about in the comments.
- A trending day or event only when it has an everyday angle (a heat wave → what happens if you don't drink water).
- Health and food: say what science and health agencies (WHO, ICMR/NIN, NHS, Mayo Clinic, Harvard Health) actually
  say, with "most healthy people" / "in moderation" where true. No scary claims, no medical advice, no diets or
  doses, nothing about diseases or medicines; end health topics on a sensible everyday takeaway.
- NEVER pick: politics, religion debates, crime, accidents, disasters or deaths, health scares, celebrity gossip,
  anything a parent wouldn't want a child to hear, or anything you can't verify.
- Skip topics already in `used_topics.txt` or `published.txt` (same subject = skip, even if worded differently).
- If nothing fits, use the backup topic from the prompt.
- Put the final topic in meta.json `topic`, and add `"trend": "everyday question"` (or what was trending and where).

## Engagement (every video)
- Line 1: "మీకు తెలుసా?" + the everyday question (see Defaults). Line 2 turns it to the viewer's own life
  ("మీరు రోజూ ఇలా చేస్తారా?" / "Do you do this every day?") and opens the loop.
- NEVER ask viewers to comment in the video: no spoken line, subtitle or on-screen text such as "కామెంట్ చేయండి",
  "comment below" or "guess in the comments". The only ask is the subscribe call at the end.
- The second-to-last line gives the clear answer/takeaway; the last line is the subscribe call as usual.
- The `intro` in meta.json ends with a question that invites comments ("మీరు ఈ అలవాటు ఉందా? కామెంట్‌లో చెప్పండి!").

## Style choice (`auto`)
Default for EVERY topic: **`tall-tale`**, the look of the chatbot (Tay) video: flat cartoon people with big round heads
acting in a sunny 3D world, drawn entirely in code. The channel owner chose it for all videos. Read its `STYLE.md` in
full, above all section 1b (everyday questions). It needs no image service.
- The run already sets the fast, sharp settings (`SOFTWARE_GL`, `QS`, `FPS`). Don't change them or prefix commands with others.
- Minutes are limited: write all shots first, then `check`; one contact sheet at step 1.0, fix, `frames` for the fixed
  moments only; ONE full render. Don't render drafts.
- Doodles and `scene` prompts are only for `ai-animation`; skip them here.
- Only if the 3D page can't start or `check` still fails after 4 fixes (before you have called ElevenLabs): use
  `ai-animation` for today and say so in your message.
`ai-animation` (AI-drawn scenes via Cloudflare Workers AI at 8 steps) otherwise only when asked by name. The blurry
Pollinations fallback is OFF: never turn it on.
Keep the channel's look consistent: don't set `art_style` in script.json. The look (pixar, anime or storybook) comes from
brand.yaml or the run's `look` input (env `ART_STYLE`), and scenes.py applies it.
Other styles only when the topic or prompt asks for them by name: `real-footage` (stock video; env `PIXABAY_API_KEY`),
`inside-out`, `stick-story`, `paper-atlas`, `deep-dive`, `night-file`.
Cost guard for `ai-animation`: run `tools/scenes.py . --cost` first; at most 14 scenes per video, and re-draw a scene at
most once (the free Cloudflare allowance is 10,000 neurons per rolling 24 hours, shared by all runs; one scene costs
about 430 neurons, so it covers ONE video a day: aim for 10-12 scenes).

## Content rules
- Every fact checked with WebSearch/WebFetch against reliable sources (encyclopedias, science agencies, universities,
  museums, major news); list them in `script.json` "sources" and meta.json. If a "fact" turns out false or unsure, say
  so in the video (myth-busting) or pick the true angle. Traditional stories are labelled as stories, in Telugu too.
- Family-friendly: nothing a parent would mind a child hearing.
- Health and body topics: accurate, no medical advice, no gore, no scary misinformation.
- No real private people, no copyrighted characters or logos, no other creator's script. Original writing only.
- Make each video genuinely different (angle, style, structure), not a template with words swapped.

## Build and output contract
1. `bash .claude/skills/faceless-shorts/scripts/new_video.sh <style> <short-name>` → project in `~/faceless-shorts/<short-name>/`.
2. `ai-animation`: write `script.json` (Telugu mode + `characters` + a concrete `scene` per line), then follow
   `styles/ai-animation/STYLE.md`, but draw the scenes BEFORE voicing: voice_te.py --estimate → scenes.py →
   voice_te.py → build.py cues → mix.py → draft → contact sheet → LOOK and re-draw bad scenes → final.
   Image source: Cloudflare (sharp). Note in your final message how many scenes it drew. Only if scenes.py exits
   with "ALL IMAGE SOURCES FAILED" (before you have called ElevenLabs): switch this video to the `real-footage` style
   (same script, add a `search` per line, footage.py), so there is still a video today, and say so in your message. `real-footage`: same with a `search` per line and footage.py. Other styles: `script.json` + `src/shots.js`; timing with `voice_te.py` only; then
   check → cues → mix → QA with the contact sheet, as SKILL.md sections 3-4 say.
3. Final render straight into the repo: `mkdir -p "$GITHUB_WORKSPACE/out"` then
   `ai-animation` / `real-footage`: `python3 tools/build.py video "$GITHUB_WORKSPACE/out/short.mp4" .`
   `tall-tale` and the other code-drawn styles: `node tools/capture.mjs video renders/film.mp4`, then
   `python3 "$GITHUB_WORKSPACE/.claude/skills/faceless-shorts/scripts/brand_end.py" renders/film.mp4 "$GITHUB_WORKSPACE/out/short.mp4" .`
   (badge, watermark, animated end card). Look at one frame from the last second.
4. Write `$GITHUB_WORKSPACE/out/meta.json` (UTF-8). The workflow then builds the branded description, tags, playlists
   and `metadata.txt` from it with `ci/finalize_meta.py` (don't write a description or hashtags yourself):
```json
{
  "topic": "<the topic>",
  "style": "<the style the final video was really made in (real-footage if you fell back)>",
  "pillar": "<one pillar name from config/brand.yaml>",
  "title": "<Telugu curiosity hook> | <English title>   (Telugu first, max 90 characters, may end with one emoji)",
  "intro": "<2-3 lines Telugu about this video>\n<1 line English>",
  "thumb_span": [<start>, <end>],
  "topic_tags": ["<5-8 topic-specific tags, e.g. taj mahal, shah jahan>"],
  "sources": ["<Publisher: page title - https://url>", "..."],
  "script": [{"te": "<line>", "en": "<line>"}]
}
```
   `thumb_span` = the start and end (seconds, from data/lines.json) of the scene that best SHOWS THE TOPIC: the food,
   person or object the title is about. It becomes the thumbnail's background. Never a door, a question mark, a plain
   background or the end card, and at least 2.5 s into the video.
5. Final message: title, style, pillar, length, what QA caught and fixed, and the ElevenLabs character count.
