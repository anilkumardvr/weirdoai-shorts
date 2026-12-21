# WeirdoAI Shorts: rules for Claude

This repo makes one YouTube Short a day for **WeirdoAI** (@Weirdo_4I): strange facts, "what happens if…", weird history and
science, narrated in **Telugu** with **English subtitles**. You make the video with the `faceless-shorts` skill in
`.claude/skills/faceless-shorts/` (read its `SKILL.md`, its section **2b. Telugu narration + English subtitles**, and the
chosen style's `STYLE.md` in full before planning).

## This is an unattended run (GitHub Actions)
- Nobody is there to answer. Never ask questions or wait for "Build it?": skip the intake and the plan approval, take the
  defaults below, and decide. The human reviews the finished video later and approves or rejects the upload.
- Topic and style come from the prompt (also in env `WEIRDOAI_TOPIC`, `WEIRDOAI_STYLE`). Style `auto` = you choose.
- Do NOT upload anywhere, commit, push, or edit `topics.yml`, `published.txt`, `ci/` or `.github/`. The workflow does that.
- Skip `setup.sh` and `selftest.sh`: the workflow already installed what Telugu mode needs (Node 22, ffmpeg with
  libass, Chrome, numpy, scipy). Kokoro and Whisper are not needed for Telugu.
- Never print `CLOUDFLARE_API_TOKEN`, `FAL_KEY`, `PIXABAY_API_KEY` or `PEXELS_API_KEY` either.
- Never print, echo or write `ELEVENLABS_API_KEY` or any other secret. Don't run `env` or `printenv`.
- If something can't be done (voice API error, render keeps failing), stop and explain the error clearly in your final
  message. Don't fake the output: no silent video, no estimated-timing video in place of the real voice.

## Defaults
- Telugu mode: `"lang": "te"`, voice from env `ELEVENLABS_VOICE_ID` (leave `el_voice` out of script.json), model
  `eleven_v4`; if ElevenLabs rejects that model, set `"el_model": "eleven_v3"` and retry once.
- Length 30-45 s (hard limit 58 s). About 9-13 lines.
- Spoken Telugu: everyday conversational Telugu (Telangana/Andhra neutral), energetic and curious, like telling a friend
  something wild. English loanwords where Telugu speakers really use them. Numbers written as spoken Telugu words.
- Hook in the first 2 seconds. Last line loops back to the first or ends with a punchy twist.
- English subtitles: `en` = natural English meaning of each line; `caps` = 1-3 word chunks, one yellow word.
- EVERY video ends with a spoken Telugu follow call as its last line (vary the wording each time), e.g.
  "ఇలాంటి మరిన్ని ఆసక్తికరమైన విషయాల కోసం, వీర్డో ఏఐని ఫాలో అవ్వండి!" with `caps` like "FOLLOW FOR | *MORE".
  The `ai-animation` and `real-footage` styles add the "FOLLOW @Weirdo_4I" end card and the watermark itself; in other styles show
  `@Weirdo_4I` in the last caption or an end card.
- Music: the built-in bed.
- Cost guard: run `voice_te.py <proj> --cost` first; if it is over 1500 characters, shorten the script. Voice ONCE: lock
  the Telugu text before calling ElevenLabs (preview the cut with `--estimate` first).

## Style choice (`auto`)
Default for EVERY topic: **`ai-animation`** (an AI-drawn 3D animated-film scene per line; free via Cloudflare Workers AI,
env `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN`; paid fal.ai only if `FAL_KEY` is set and Cloudflare isn't).
Keep the channel's look consistent: use the default `art_style` unless the user asks otherwise.
Other styles only when the topic or prompt asks for them by name: `real-footage` (stock video; env `PIXABAY_API_KEY`),
`inside-out`, `stick-story`, `paper-atlas`, and the 3D styles (`deep-dive`, `night-file`, `tall-tale`: no graphics
card here, 30-45 min, need `SOFTWARE_GL=1 QS='&res=0.6&aa=0&shadow=1024' FPS=24` before every `node tools/capture.mjs`).
Cost guard for `ai-animation`: run `tools/scenes.py . --cost` first; at most 14 scenes per video, and re-draw a scene at
most twice (the free Cloudflare allowance is about 100 scenes a day, shared by all runs that day).

## Content rules
- Every fact checked with WebSearch/WebFetch against reliable sources; list them in `script.json` "sources" and meta.json.
  If a "fact" turns out false or unsure, say so in the video (myth-busting) or pick the true angle.
- Health and body topics: accurate, no medical advice, no gore, no scary misinformation.
- No real private people, no copyrighted characters or logos, no other creator's script. Original writing only.
- Make each video genuinely different (angle, style, structure), not a template with words swapped.

## Build and output contract
1. `bash .claude/skills/faceless-shorts/scripts/new_video.sh <style> <short-name>` → project in `~/faceless-shorts/<short-name>/`.
2. `ai-animation`: write `script.json` (Telugu mode + `characters` + a concrete `scene` per line), then follow
   `styles/ai-animation/STYLE.md`: voice_te.py → scenes.py → build.py cues → mix.py → draft → contact sheet → LOOK
   and re-draw bad scenes → final. `real-footage`: same with a `search` per line and footage.py. Other styles: `script.json` + `src/shots.js`; timing with `voice_te.py` only; then
   check → cues → mix → QA with the contact sheet, as SKILL.md sections 3-4 say.
3. Final render straight into the repo: `mkdir -p "$GITHUB_WORKSPACE/out"` then
   `ai-animation` / `real-footage`: `python3 tools/build.py video "$GITHUB_WORKSPACE/out/short.mp4" .`
   other styles: `node tools/capture.mjs video "$GITHUB_WORKSPACE/out/short.mp4"` (with the 3D prefix if needed).
4. Write `$GITHUB_WORKSPACE/out/meta.json` (UTF-8):
```json
{
  "topic": "<the topic>",
  "style": "<style used>",
  "title": "<Telugu hook> | <English title>   (max 90 characters, may end with one emoji)",
  "description": "<2-3 lines Telugu>\n\n<1-2 lines English>\n\nFollow @Weirdo_4I for more!\n\nSources: <short list>\nVisuals: AI-generated (or Footage: Pixabay)\n\n#telugu #shorts #weirdoai #facts",
  "tags": ["telugu facts", "weird facts", "telugu shorts", "..."],
  "category_id": "27",
  "sources": ["..."],
  "script": [{"te": "<line>", "en": "<line>"}]
}
```
   `category_id`: 27 Education (default), 24 Entertainment (funny stories), 28 Science & Technology.
5. Final message: title, style, length, what QA caught and fixed, and the ElevenLabs character count.
