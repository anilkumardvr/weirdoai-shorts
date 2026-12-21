# WeirdoAI Shorts pipeline

One Telugu-narrated, English-subtitled YouTube Short a day for **WeirdoAI (@Weirdo_4I)**, made on GitHub Actions:

```
daily schedule ─┐
                ├─► "WeirdoAI daily short" ─► preview link + script on the run page
Run workflow ───┘    Claude Code + faceless-shorts skill + ElevenLabs
 (optional topic)
                     YOU watch it, then run "Publish approved Short":
                       publish ─► Zapier ─► YouTube, topic recorded in published.txt
                       skip    ─► nothing uploaded, topic recorded as skipped
```

| file | what it is |
|---|---|
| `topics.yml` | the topic queue (`- topic \| style`). Edit any time, even from the GitHub app |
| `published.txt` | topics already uploaded (skipped next time) |
| `CLAUDE.md` | the channel's rules Claude follows on every run |
| `.claude/skills/faceless-shorts/` | the video skill, with Telugu mode (`scripts/voice_te.py`) |
| `.github/workflows/daily-short.yml` | makes the Short (daily + on demand) |
| `.github/workflows/publish.yml` | your Approve button: publish or skip the latest Short |
| `ci/` | topic picker, output check, temp-host upload, Zapier publish |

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
| `ZAPIER_HOOK_URL` | Secret | the Catch Hook URL from step 4 (`https://hooks.zapier.com/...`) |
| `ELEVENLABS_VOICE_ID` | **Variable** | voice id of "Vagmin – Energetic Social Media Host" (ElevenLabs → My Voices → ⋯ → Copy voice ID) |

Type secrets into GitHub only. Never commit them, never paste them in chat.

### 3. The Approve button
Nothing to set up: it's the **Publish approved Short** workflow (Actions tab → Run workflow → `publish` or `skip`).
GitHub's built-in deployment approvals only work in public repos on the Free plan, so this keeps the repo private.

### 4. The Zap (zapier.com → Create Zap)
1. Trigger: **Webhooks by Zapier → Catch Hook**. Copy its URL into the `ZAPIER_HOOK_URL` secret.
2. Make one Short (step 5) and run **Publish approved Short** once, so Zapier receives a sample to map fields from.
3. Action: **YouTube → Upload Video**, connect the WeirdoAI channel, and map:
   Video ← `video_url` · Title ← `title` · Description ← `description` · Privacy ← `privacy` ·
   Category ← `category_id` · Tags ← `tags` · Made for kids ← No.
4. Turn the Zap on.

Webhooks by Zapier may need a paid Zapier plan (they offer a trial). Uploading through Zapier works because Zapier's
YouTube app is verified by Google; uploads from your own unverified API project would be locked private.

### 5. Test
Actions → **WeirdoAI daily short** → **Run workflow** → Run. When it finishes, open the run: its summary has the preview
link, the Telugu + English script and the sources. Then Actions → **Publish approved Short** → privacy **private** → Run,
and check the channel.

## Day to day
- It runs by itself every day at 13:07 UTC (`cron` in the workflow) with the next topic from `topics.yml`.
- On demand: Run workflow, type a topic, pick a style.
- When a run finishes, open it, watch the preview, then run **Publish approved Short** (`publish` or `skip`).
- If you do neither, the next daily run makes a fresh take of the same topic.

## Costs and limits
- **GitHub Actions** minutes (private repos have a monthly free allowance): 2D styles take about 10-20 min per run,
  3D styles about 40-60 min (no graphics card on the runner). `auto` prefers 2D.
- **ElevenLabs**: billed by characters, about 300-600 per Short. Claude caps a script at 1500.
- **Claude**: each run uses your Claude plan's usage; a long day of other work can make a run wait or fail.
- **YouTube monetization**: mass-produced, templated AI videos can be refused monetization. The approval step is where
  you keep each video worth watching; vary topics and styles.
