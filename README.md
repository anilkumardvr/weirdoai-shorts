# మీకు తెలుసా (Meeku Telusa): daily Telugu Shorts pipeline

One Telugu-narrated, English-subtitled YouTube Short a day for **మీకు తెలుసా: "Did You Know?"**
([@MeekuTelusaWorld](https://www.youtube.com/@MeekuTelusaWorld)), made on GitHub Actions.
*ప్రతి ప్రశ్న వెనుక ఒక అద్భుతమైన కథ!* (Behind every question, an amazing story!)

```
daily schedule ─┐
                ├─► "meeku-telusa-daily-short" ─► Release: short.mp4 + metadata.txt (title, description, tags)
Run workflow ───┘    Claude Code + faceless-shorts skill + ElevenLabs + free AI scenes
 (optional topic)
                     YOU download it and upload it in the YouTube app (nothing is uploaded automatically),
                     then run "meeku-telusa-mark-uploaded":  uploaded ─► topic recorded · skip ─► topic skipped
```

## Branding

All channel branding lives in **one file, `config/brand.yaml`**, plus the images in `assets/brand/`. To rebrand,
edit only those. The renderer, Claude's instructions, the metadata builder and the tests all read it.

| what | where |
|---|---|
| Name, handle, URL, tagline | `config/brand.yaml` → `name`, `handle`, `url`, `tagline` |
| Colours: Midnight Navy `#071426`, Electric Blue `#00BFFF`, Golden Yellow `#FFD700`, White `#FFFFFF` | `colors` |
| Hook ("మీకు తెలుసా?"), spoken Subscribe call examples, tone | `script` |
| Content pillars = playlists (Amazing Facts, What If, Space Mysteries, Hidden History, Science Explained, Future Technology, Human Body, World Mysteries, + Shorts) | `pillars`, `always_playlist` |
| Description template, base tags, hashtags, AI-disclosure reminder | `metadata` |
| Watermark (bottom-right, 80 %), end-card logo, hook badge, end card | `video` + `assets/brand/watermark.png` (300×300 transparent), `assets/brand/logo.png` (800×800) |
| Fonts: Inter (English captions), Noto Sans Telugu + Ramabhadra (Telugu on screen) | `fonts` + `assets/fonts/` (SIL Open Font License) |

The images in `assets/brand/` are simple placeholders (a gold "?" on navy). Replace them with your own files of the
same names and sizes.

On screen (ai-animation and real-footage styles): white English captions with one gold word and navy outlines, a
"మీకు తెలుసా?" badge for the first 2.5 s, the watermark for the whole video, and an end card with the logo, the
channel name in Telugu, the handle and a Subscribe button.

## Files

| file | what it is |
|---|---|
| `config/brand.yaml` | the channel's branding (see above) |
| `assets/brand/`, `assets/fonts/` | watermark, logo, fonts |
| `topics.yml` | the topic queue (`- topic \| style \| pillar`). Edit any time, even from the GitHub app |
| `published.txt` | topics already uploaded (skipped next time) |
| `CLAUDE.md` | the rules Claude follows on every run (script, facts, sources, output) |
| `.claude/skills/faceless-shorts/` | the video skill, with Telugu mode (`scripts/voice_te.py`) |
| `.github/workflows/daily-short.yml` | **meeku-telusa-daily-short**: makes the Short (daily + on demand) |
| `.github/workflows/publish.yml` | **meeku-telusa-mark-uploaded**: records the topic as uploaded or skipped |
| `ci/` | topic picker, metadata builder (`finalize_meta.py`), output check, summaries, topic recording |
| `tests/` | branding, metadata and Telugu-font tests (`python -m unittest discover -s tests`) |

## One-time setup

### 1. Secrets and variables  (repo → Settings → Secrets and variables → Actions)
| name | kind | value |
|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Secret | run `claude setup-token` on your Mac and paste the token (uses your Claude plan) |
| `ELEVENLABS_API_KEY` | Secret | your ElevenLabs API key |
| `ELEVENLABS_VOICE_ID` | **Variable** | the channel's Telugu voice (ElevenLabs → My Voices → ⋯ → Copy voice ID) |
| `CLOUDFLARE_API_TOKEN` | Secret | free Cloudflare API token with the **Workers AI** permission: draws the AI animation scenes |
| `CLOUDFLARE_ACCOUNT_ID` | **Variable** | your Cloudflare account ID (dashboard → Workers AI → "Use REST API") |
| `FAL_KEY` | Secret | optional, paid: fal.ai key for sharper image models |
| `PIXABAY_API_KEY` | Secret | free key from https://pixabay.com/api/docs/: stock footage for the real-footage style |

Type secrets into GitHub only. Never commit them, never paste them in chat.

### 2. Test
Actions → **meeku-telusa-daily-short** → **Run workflow** → Run. When it finishes, open the run: its summary has the
download link, title, description and tags.

## Day to day
- It runs by itself 4 times a week (00:17 UTC on Wed, Fri, Sat, Sun = 7:17 pm Toronto on Tue, Thu, Fri, Sat, just
  after the free Cloudflare image allowance resets) with the next topic from `topics.yml`, so a video is ready the
  evening before each India upload day. Schedule it in YouTube Studio:
  **Wed and Fri ~6:30 pm IST** (8:00 am Toronto), **Sat and Sun ~11:00 am IST** (12:30 am Toronto).
- On demand: Run workflow, type a topic, pick a style.
- Test: Run workflow with **mode = test** makes a private preview with a free voice. It uses no ElevenLabs credits, records
  no topic and posts nothing. Don't publish it: the free voice is licensed for non-commercial use only.
- When a run finishes: open its Release (or Artifacts → `meeku-telusa-video`), download `short.mp4` and
  `metadata.txt`, upload the Short in the YouTube app copying the title, description and tags, set the **altered or
  synthetic content** disclosure as needed, and add it to the suggested playlists. Then run
  **meeku-telusa-mark-uploaded** (`uploaded`, or `skip` if you didn't use it).
- If you do neither, the next daily run makes a fresh take of the same topic.

## Instagram (automatic Reels)

The **meeku-telusa-instagram** workflow is the Publish button for Instagram. After a render, run it from the GitHub
app: `next peak time` queues the video and it is posted by itself at the next India peak slot (weekdays 6:30 pm IST,
weekends 11:00 am IST, one video per slot); `now` posts it straight away. It uses the caption from `metadata.txt`, asks
Instagram for its AI label (`instagram.ai_label` in brand.yaml), and records every post in `instagram_posted.txt`, so
a video is never posted twice. YouTube stays manual for now: API uploads from unaudited apps are locked private.

One-time setup (done on Dec 21, 2026):
1. Instagram account is **Professional** (Creator or Business).
2. Meta developer account + app **Meeku Telusa Publisher** (use case "Manage messaging & content on Instagram"),
   business portfolio **Meeku Telusa** with @meekutelusaworld added, and @meekutelusaworld as **Instagram Tester**.
3. App → Use cases → Instagram API → **API setup with Unified login** → configuration "Instagram API (unified login)"
   → **Generate token** for @meekutelusaworld. This is a system-user token that **never expires**.
4. Secret **`IG_ACCESS_TOKEN`** = that token. The Instagram account ID is `instagram.user_id` in `config/brand.yaml`.

If the token ever stops working (for example after removing the app's access in Instagram → Settings → Apps and
websites), generate a new one in step 3 and update the secret.

## Topic research, hooks and thumbnails

Parts of Jake Schincariol's [youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill) (MIT), adapted
for Telugu Shorts:

- **Hooks:** every run writes five openings, scores them (`.claude/skills/telugu-hooks/`) and avoids the last three
  formulas in `hooks_log.txt`. The score is a checklist, not a view prediction.
- **Thumbnails:** short text that differs from the title, on a frame that shows the topic.
- **Topics (optional):** add channel handles to `config/niche.yaml` and a free YouTube Data API key as the secret
  `YOUTUBE_API_KEY` (Google Cloud console → enable "YouTube Data API v3" → Credentials → API key, restricted to that
  API). Each run then lists videos that beat their own channel's usual views. Without them this step is skipped.
- **Lessons:** `research/learnings.md` holds what your own retention charts showed. Every script reads it.

## Costs and limits
- **GitHub Actions** minutes (private repos have a monthly free allowance): ai-animation takes about 10-15 min per run.
- **ElevenLabs** (free plan): about 550-650 characters per Short; Claude caps a script at 1500.
- **AI scenes**: Cloudflare Workers AI first (free 10,000 neurons per rolling 24 h ≈ 45 scenes ≈ 3 Shorts). When it
  runs out, the remaining scenes come from **Pollinations** (free FLUX, no key; optional secret `POLLINATIONS_API_KEY`
  from a free Pollinations account raises its limits). If both fail, that day's Short is made in the stock-footage style.
- **Claude**: each run uses your Claude plan's usage.
- **YouTube monetization**: mass-produced, templated AI videos can be refused monetization. Review each video before
  you upload it, and vary topics and angles.
