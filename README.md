# మీకు తెలుసా (Meeku Telusa): one Telugu explainer a day, by itself

A friendly presenter explains one everyday question in hand-painted animated pictures. Fifty seconds, Telugu voice, Telugu
subtitles, the same opening and ending every time.

```
12:03 am India     meeku-telusa-daily-short   the one daily pipeline: voice + video + thumbnail → Release → Instagram queue → tomorrow's story
~7:20 am India     private studio             ChatGPT draws tomorrow's pictures
6:33 pm India      meeku-telusa-instagram     posts the next video in the queue (11:03 am on Saturday and Sunday)
same minute        meeku-telusa-youtube       puts the same video on YouTube with its thumbnail
Sat 5 pm, Sun 8 am meeku-telusa-weekend       the two widescreen ghost stories of the weekend, YouTube only (WEEKEND.md, topics in weekend_plan.txt)
```

Your own topic: Actions → meeku-telusa-daily-short → Run workflow → type it.

## What to change where

| what | where |
|---|---|
| Topics by date | `plan.txt` (other days: Claude picks an everyday question; backup list `topics.yml`) |
| The presenter and the drawing style | `meeku/look.yaml`, `meeku/presenter.jpg` |
| Opening and ending of every video | `meeku/clips/opening.mp4`, `ending.mp4` (the `.jpg` is used while there is no clip) |
| Name, handle, colours, goodbye lines, description, hashtags | `config/brand.yaml` |
| Writing rules | `CLAUDE.md`, example `meeku/example.yaml`; the second reader's rules `REVIEW.md` |
| The video maker | `meeku/make.py`, `chatgpt.py`, `voice.py`, `studio.py`; tests in `tests/` |

## Who draws

The pictures are drawn in the **private** repository `meeku-telusa-studio`, because a ChatGPT sign-in must never be in a public
one. It looks here a few times a day, draws the next written story with the ChatGPT plan and puts the pictures in the release
`art-<date>`. Its workflow only checks out this repository and runs `meeku/studio.py`. Its two secrets are `CODEX_AUTH_JSON`
(the sign-in) and `STUDIO_TOKEN` (a fine-grained GitHub token for these two repositories: Contents, Actions, Issues and Secrets,
read and write). When a run there says the sign-in has expired, sign in again and save `CODEX_AUTH_JSON` again.

## The optional Flow clip

When tomorrow's pictures are ready you get a GitHub notice with the best picture and a ready prompt. Make the clip in Google
Flow with the free credits, add it to that release, and it is used in the video. Do nothing and the video uses the picture.

## Secrets and variables

| name | kind | value |
|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Secret | `claude setup-token` on your Mac |
| `ELEVENLABS_API_KEY` | Secret | ElevenLabs API key |
| `ELEVENLABS_VOICE_ID` | Variable | the Telugu voice; `MEEKU_VOICE_ID` (optional) replaces it for the presenter |
| `IG_ACCESS_TOKEN` | Secret | Instagram, see below |

Type secrets into GitHub only. Never commit them, never paste them in chat.

## Instagram (automatic Reels)

The **meeku-telusa-instagram** workflow is the Publish button for Instagram. After a render, run it from the GitHub
app: `next peak time` queues the video and it is posted by itself at the next India peak slot (6:30 pm IST, one video a day, every day,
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

## YouTube

`ci/youtube.py` uploads each Short right after its Reel, straight through the owner's own Google app "Telugu Channels Uploader"
(`ci/yt_api.py`): title, description, tags, thumbnail and playlists, then public. Secret **`YOUTUBE_SIGNIN`**, set by
`ci/connect_youtube.py` (run it again if YouTube ever asks for a new sign-in). Actions → meeku-telusa-youtube → *check* tells
whether it works, *test* uploads the newest video as a private one. The "related video" can only be set in YouTube Studio.

## Exact times (Cloudflare timer)

GitHub starts scheduled jobs late, sometimes by hours. `timer/worker.js` is a free Cloudflare Worker that starts them on
time. Its first lines list the three cron triggers and the one secret it needs. GitHub's own schedule stays as a
backup and does nothing when the timer already ran. Opening the Worker's address shows whether its GitHub key works.
The key expires: make a new one before then and replace the `GITHUB_TOKEN` secret in Cloudflare.

