# మీకు తెలుసా (Meeku Telusa): one Telugu explainer a day, by itself

A friendly presenter helps with one everyday problem in hand-painted animated pictures. At least 2 minutes 40 seconds, Telugu voice,
Telugu subtitles; the same opening and goodbye, everything between them new.

```
12:03 am India     meeku-telusa-daily-short   the one daily pipeline: voice + video + thumbnail → Release → Instagram queue → tomorrow's story
~7:20 am India     private studio             ChatGPT draws tomorrow's pictures
6:32 + 8:23 pm IST meeku-telusa-instagram     posts the two videos of the day (order.txt)
after each Reel    meeku-telusa-youtube       puts the same video on YouTube with its thumbnail
7:13 + 8:43 pm IST YouTube recovery checks    catch up if an explicit post dispatch was missed
Sat and Sun 5 pm   meeku-telusa-weekend       the two widescreen ghost stories of the weekend, YouTube only (WEEKEND.md, topics in weekend_plan.txt)
```

Your own topic: Actions → meeku-telusa-daily-short → Run workflow → type it.

## The quality gate

No video goes out because it is its turn. It goes out because it was checked: [quality/README.md](quality/README.md) explains every check and setting.

```
timer → topic → brief for the writer → script → is it new? (one rewrite) → second reader checks the facts → pictures → voice → music and sounds
      → video → another Claude judges the finished video → gate: hard checks + 100 points → approved | waits for you | rejected
      → Instagram and YouTube → history/ → numbers of the channel, which the next writer sees
```

| You get | What to do |
|---|---|
| 🎬 or "queued" | nothing; it goes out at its time |
| 🟡 Not published, please look | watch it in the release named there. Good enough? Actions → **Quality: approve a video** → its name and why. Otherwise leave it: nothing happens |
| a hard check failed (rights, labels, facts, copy, broken file) | it can't be approved by hand; correct the story and make it again |

Try it without publishing anything: Actions → **Quality: dry run** (or `python -m quality dry-run <story> <video.mp4>`).

## What to change where

| what | where |
|---|---|
| Topics by date | `plan.txt` (other days: Claude picks an everyday question; backup list `topics.yml`) |
| The presenter and the drawing style | `meeku/look.yaml`, `meeku/presenter.jpg` |
| Opening and ending of every video | `meeku/clips/opening.mp4`, `ending.mp4` (the `.jpg` is used while there is no clip) |
| Name, handle, colours, goodbye lines, description, hashtags | `config/brand.yaml` |
| Limits, points and licences of the quality gate | `quality/config.yaml`, `quality/licences.yaml` |
| What the channel remembers | `history/` (every story, held and approved videos, daily numbers) |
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
app: `next peak time` queues the video and it is posted by itself at the next India peak slot (6:32 pm or 8:23 pm IST, two videos a day); `now` posts it straight away. It uses the caption from `metadata.txt`, asks
Instagram for its AI label (`instagram.ai_label` in brand.yaml) and never posts without it. A line "started" goes into
`instagram_posted.txt` before the Reel goes live, so a video is never posted twice. When such a line stays "started", look at Instagram:
put the link in its place if the Reel is there, or delete the line to post it again.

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
`ci/connect_youtube.py` (run it again if YouTube ever asks for a new sign-in, or to add `yt-analytics.readonly` for watch time). Actions → meeku-telusa-youtube → *check* tells
whether it works, *test* uploads the newest video as a private one. The "related video" can only be set in YouTube Studio.
After a successful Reel is recorded in the repository, the Instagram workflow explicitly dispatches YouTube with `post`, even if the Reel was started by the GitHub Actions bot. Two scheduled catch-ups (7:13 pm and 8:43 pm IST, subject to GitHub scheduling delays) check the existing posting ledger in case the dispatch was missed. A confirmed prior upload is skipped; an uncertain upload must be reconciled before retrying.

## Exact times (Cloudflare timer)

GitHub starts scheduled jobs late, sometimes by hours. `timer/worker.js` is a free Cloudflare Worker that starts them on
time. Its first lines list the three cron triggers and the one secret it needs. GitHub's own schedule stays as a
backup and does nothing when the timer already ran. Opening the Worker's address shows whether its GitHub key works.
The key expires: make a new one before then and replace the `GITHUB_TOKEN` secret in Cloudflare.

