# WeirdoAI Shorts pipeline

One Telugu-narrated, English-subtitled YouTube Short a day for **WeirdoAI (@Weirdo_4I)**, made on GitHub Actions:

```
daily schedule ─┐
                ├─► "WeirdoAI daily short" ─► preview link + script on the run page
Run workflow ───┘    Claude Code + faceless-shorts skill + ElevenLabs
 (optional topic)
                     YOU download it, upload it in the YouTube app (title/description/tags are on the run page),
                     then run "Mark Short as uploaded":  uploaded ─► topic recorded · skip ─► topic skipped
```

| file | what it is |
|---|---|
| `topics.yml` | the topic queue (`- topic \| style`). Edit any time, even from the GitHub app |
| `published.txt` | topics already uploaded (skipped next time) |
| `CLAUDE.md` | the channel's rules Claude follows on every run |
| `.claude/skills/faceless-shorts/` | the video skill, with Telugu mode (`scripts/voice_te.py`) |
| `.github/workflows/daily-short.yml` | makes the Short (daily + on demand) |
| `.github/workflows/publish.yml` | "Mark Short as uploaded": records the topic as uploaded or skipped |
| `ci/` | topic picker, output check, preview-link upload, topic recording |

## One-time setup

### 1. Push this folder to a new **private** repo
```bash
cd ~/weirdoai-shorts
git init -b main && git add . && git commit -m "WeirdoAI Shorts pipeline"
gh repo create weirdoai-shorts --private --source . --push      # or create it on github.com and git push
```

### 2. Secrets and variables  (repo → Settings → Secrets and variables → Actions)
| name | kind | value |
|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Secret | run `claude setup-token` on your Mac and paste the token (uses your Claude plan) |
| `ELEVENLABS_API_KEY` | Secret | your ElevenLabs API key |
| `CLOUDFLARE_API_TOKEN` | Secret | free Cloudflare API token with the **Workers AI** permission: draws the AI animation scenes (free daily allowance) |
| `CLOUDFLARE_ACCOUNT_ID` | **Variable** | your Cloudflare account ID (dashboard → Workers AI → "Use REST API") |
| `FAL_KEY` | Secret | optional, paid: fal.ai key for sharper image models |
| `PIXABAY_API_KEY` | Secret | free key from https://pixabay.com/api/docs/ (log in; the key is shown under "Parameters"). Stock footage for the real-footage style |
| `ELEVENLABS_VOICE_ID` | **Variable** | voice id of "Vagmin – Energetic Social Media Host" (ElevenLabs → My Voices → ⋯ → Copy voice ID) |

Type secrets into GitHub only. Never commit them, never paste them in chat.

### 3. Test
Actions → **WeirdoAI daily short** → **Run workflow** → Run. When it finishes, open the run: its summary has the
download link, title, description, tags, the Telugu + English script and the sources.

## Day to day
- It runs by itself every day at 13:07 UTC (`cron` in the workflow) with the next topic from `topics.yml`.
- On demand: Run workflow, type a topic, pick a style.
- When a run finishes: open it, download the video, upload it in the YouTube app, then run **Mark Short as uploaded**
  (`uploaded`, or `skip` if you didn't use it).
- If you do neither, the next daily run makes a fresh take of the same topic.

## Costs and limits
- **GitHub Actions** minutes (private repos have a monthly free allowance): 2D styles take about 10-20 min per run,
  3D styles about 40-60 min (no graphics card on the runner). `auto` prefers 2D.
- **ElevenLabs**: billed by characters, about 300-600 per Short. Claude caps a script at 1500.
- **Claude**: each run uses your Claude plan's usage; a long day of other work can make a run wait or fail.
- **YouTube monetization**: mass-produced, templated AI videos can be refused monetization. The approval step is where
  you keep each video worth watching; vary topics and styles.
