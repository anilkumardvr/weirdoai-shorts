# మీకు తెలుసా (Meeku Telusa): one Telugu explainer a day, by itself

A friendly presenter explains one everyday question in hand-painted animated pictures. Fifty seconds, Telugu voice, English
subtitles, the same opening and ending every time.

```
~7:17 pm Toronto   meeku-telusa-daily-short   Claude writes → ChatGPT draws → ElevenLabs speaks → video + thumbnail → Release
right after        meeku-telusa-tomorrow      tomorrow's story and pictures are prepared, with one picture for a Flow clip
6:33 pm India      meeku-telusa-instagram     posts the next video in the queue (11:03 am on Saturday and Sunday)
by hand            YouTube                    download from the Release, upload, then run meeku-telusa-mark-uploaded
```

Your own topic: Actions → meeku-telusa-daily-short → Run workflow → type it.

## What to change where

| what | where |
|---|---|
| Topics by date | `plan.txt` (other days: Claude picks an everyday question; backup list `topics.yml`) |
| The presenter and the drawing style | `meeku/look.yaml`, `meeku/presenter.jpg` |
| Opening and ending of every video | `meeku/clips/opening.mp4`, `ending.mp4` (the `.jpg` is used while there is no clip) |
| Name, handle, colours, goodbye lines, description, hashtags | `config/brand.yaml` |
| Writing rules | `CLAUDE.md`, example `meeku/example.yaml` |
| The video maker | `meeku/make.py`, `chatgpt.py`, `voice.py`, `flow.py`; tests in `tests/` |

## ChatGPT sign-in (once)

**Keep this repository private.** Use a sign-in made only for this repository. On your Mac:

```sh
export CODEX_HOME="$HOME/.codex-meeku"
mkdir -p "$CODEX_HOME" && echo 'cli_auth_credentials_store = "file"' > "$CODEX_HOME/config.toml"
codex login
gh secret set CODEX_AUTH_JSON --repo OWNER/REPO < "$CODEX_HOME/auth.json" && rm "$CODEX_HOME/auth.json"
```

ChatGPT renews this sign-in from time to time and the workflow saves the new copy. That needs the secret `SECRETS_TOKEN`: a
fine-grained GitHub token for this repository only, with Secrets set to Read and write.

## The optional Flow clip

After each video you get a GitHub notice with tomorrow's best picture and a ready prompt. Make the clip in Google Flow with
the free credits, add it to that release, and it is used in the video. Do nothing and the video is made with the picture.

## Secrets and variables

| name | kind | value |
|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Secret | `claude setup-token` on your Mac |
| `CODEX_AUTH_JSON`, `SECRETS_TOKEN` | Secrets | see above |
| `ELEVENLABS_API_KEY` | Secret | ElevenLabs API key |
| `ELEVENLABS_VOICE_ID` | Variable | the Telugu voice; `MEEKU_VOICE_ID` (optional) replaces it for the presenter |
| `IG_ACCESS_TOKEN` | Secret | Instagram, see below |

Type secrets into GitHub only. Never commit them, never paste them in chat.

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

## Exact times (Cloudflare timer)

GitHub starts scheduled jobs late, sometimes by hours. `timer/worker.js` is a free Cloudflare Worker that starts them on
time. Its first lines list the three cron triggers and the one secret it needs. GitHub's own schedule stays as a
backup and does nothing when the timer already ran. Opening the Worker's address shows whether its GitHub key works.
The key expires: make a new one before then and replace the `GITHUB_TOKEN` secret in Cloudflare.

