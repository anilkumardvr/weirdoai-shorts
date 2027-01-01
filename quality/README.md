# quality/: the gate before publishing

The same code is in both channel repositories; only `config.yaml`, `licences.yaml` (the plan) and `REVIEW_VIDEO.md` belong to one channel.
It is a first judgement by machines. It proves neither that nobody holds a right nor that YouTube or Instagram will pay.

## What happens when

| Step | Command | Stops when |
|---|---|---|
| before writing | `python -m quality brief ID` | |
| after writing | `guard ID`, `script ID` | too close to an earlier story, sources missing. One rewrite, then the run fails and nothing is paid for |
| after the fact check | the strict reader, `draft` | never: a script under 8 points in value, narration, pacing or accuracy is improved once by an editor before anything is paid for |
| after rendering | `frames ID`, the reviewer, `verdict`, `gate ID` | a hard check fails (**rejected**), or points or a judgement are missing (**manual_review**) |
| before every post | `allowed REPORT SHA256 OLDER` | no approved report for exactly this file (compared by its SHA-256) |
| any time | `dry-run ID [VIDEO]` | never; it only reports |

`python -m quality` without a command lists all of them. Exit codes: 0 fine, 3 not accepted, 4 waits for the owner, 5 rejected.

## Hard checks (no score can outweigh them)

- **originality**: nothing over a `reject` limit; no more than `reused_pictures` pictures of one earlier video
- **rights**: every part of the video has a source in `licences.yaml` that allows paid use; paid ElevenLabs plan; a permitted voice
- **audio**: all sound of the video comes from ElevenLabs, from a model that `licences.yaml` permits; there is a voice and a music of its own; no music heard in an earlier video
- **disclosure**: the publishers still send YouTube's and Instagram's AI labels and the right audience
- **file**: size, length, loudness, black or frozen or blurred picture, voice in time with the picture and not under the music, no line cut off
- **reviewer**: seven yes/no questions (`review.py`): new idea, supported facts, honest title, right for its viewers, no expert advice, no borrowed characters, no fake photos

## The 100 points

originality 20, value 20, pictures 15, voice and sound 15, pacing 15, correctness 15. Measured by code where a number can be measured, otherwise by the reviewer (another Claude than the writer).
What nobody judged gives no points, so a video without a review can't pass.

## Files

| File | Content |
|---|---|
| `out/quality-report.json` | decision, points, reasons, measurements, cost; attached to the release |
| `out/asset-manifest.json` | every part with source, provider, licence, page that says so, date, SHA-256; attached to the release |
| `history/registry.jsonl` | every story ever written: text, plot, title, picture prints, links, points, cost. Nothing is ever removed |
| `history/manual_review.jsonl`, `approvals.jsonl` | what was held and why; who approved it and why |
| `history/audio.jsonl` | the audio registry: one line per recording and video, with file name, video, kind, day it was made, model, paid use allowed or not, generation id, credits, prompt, SHA |
| `history/analytics.jsonl` | one line per story and day: views, likes, comments, shares; watch time and subscribers when the sign-in may read them |

## Settings (`config.yaml`)

| Setting | Meaning |
|---|---|
| `channel`, `stories`, `not_stories` | name, folder of the story files, files in it that are no stories |
| `states.made`, `states.published` | lists of the pipeline that tell how far a story is (`column`: where its id or title stands; `need`: a word the line must have) |
| `links` | where the published links stand (`files`, or `release_tag` for release notes), folder of `yt_api.py`, the Instagram account by id or name |
| `audience.daily`, `.wide` | who the video is for; the reviewer reads it |
| `sources_needed` | how many sources with a link a script must list |
| `source_kinds` | words of which one must stand in `source` (where a tale comes from) |
| `originality.fixed_lines` | lines that are the same in every video and aren't compared |
| `originality.limits` | `reject` and `warn` from 0 (nothing alike) to 1 (the same) for `copied` (same runs of five words), `wording`, `storyline`, `title`, `topic` |
| `originality.series` | stories that share people and places on purpose: `factor` widens the limits between them |
| `originality.tellings`, `.telling_gap` | the ways of telling a writer chooses from, and for how many stories one rests |
| `originality.fixed_pictures` | picture prints that may repeat (optional) |
| `audio.moods`, `.moods_wide` | moods for a story without a `music:` of its own |
| `audio.music_seconds` | length of the new piece of music for a daily video (weekend stories: 50) |
| `audio.music_below`, `.effects_below` | dB that music and effects are kept below the voice; the renderer turns them down by itself |
| `audio.most_credits`, `.most_credits_wide` | a run that would take more ElevenLabs credits is stopped |
| `audio.reuse_window`, `.reuse_most` | library sounds heard in so many of the last videos rest; the writer is told |
| `audio.pronunciation` | seconds that ElevenLabs listens to, its model, and how much of a line it must understand |
| `audio.forbidden_prompts` | patterns that never go to ElevenLabs: names of songs, films, artists, "in the style of" |
| `voices.main`, `.library` | repository variables with the storyteller's voice, and the permitted voices of the characters |
| `script_source`, `picture_source`, `sound_library`, `flow_clips`, `fixed_assets` | what a video is made of, for the asset manifest |
| `formats` | size and length in seconds for `daily`, `wide` (weekend) and `reel` |
| `disclosure` | text that must stand in the publishing code (`must_have`), and what is wrong when it is gone (`why`) |
| `most_hashtags` | more than this is refused |
| `quality.pass_mark`, `.weights` | points needed, points per part |
| `quality.standing_yes`, `.standing_yes_why` | near misses from this score on go out without asking the owner, when the reviewer judged them, every hard check passed and nothing is open; 0 switches it off |
| `quality.lufs`, `.lufs_hard` | loudness for full points; outside the second pair: rejected |
| `quality.voice_above` | dB the voice should stand above the music |
| `quality.late_seconds` | how far the voice may be from its picture and subtitle |
| `quality.pace`, `.pace_hard` | characters a second; a line outside the second pair is cut off or incomplete |
| `quality.sharpness`, `.sharpness_hard` | sharpness for full points; below the second: rejected |
| `quality.shot_seconds`, `.black_seconds`, `.frozen_seconds`, `.reused_pictures` | length of a shot, longest black and still picture, most pictures shared with one earlier video |
| `costs` | ElevenLabs credits per character, new sound, minute of music and minute listened to, price and credits of the plan: an estimate, with a warning above 80 % of the month |

## Licences (`licences.yaml`)

A source counts only when `commercial: true` and `evidence` names the page. `review_by` is the day by which every page must be read again; after it the gate rejects everything **on purpose**.
Google Flow clips are `unconfirmed`: a video with one is rejected until the owner has checked the terms and changed it. A clone of a voice is refused unless its id stands in `own_clones` (only the owner's own voice, or with written consent).

`elevenlabs.used_by` must say who uses ElevenLabs: Eleven Music allows an individual on every plan, a company only from Scale on. While it says `unknown`, every video waits for the owner.

## Sound

ElevenLabs makes all of it: the voices, a new piece of music for every story (the channel's instruments, the story's own mood from its `music:` line), ambience and effects.
Nothing is ever put in its place: when a recording can't be made after its retries, the run stops, nothing is published and the owner gets a notice; the next start goes on
with what is already paid for. Every recording is kept (`ak-audio` or `mt-audio`, cached between runs) with a note about its model, credits and id, so nothing is paid twice.
The greeting, the subscribe line and the goodbye are the same recordings in every video on purpose.

Is the pronunciation right? ElevenLabs writes down what it hears in the first line and the riskiest others, and that is compared with the script. It needs the permission
"Speech to Text" on the API key; without it the video isn't stopped, but the report says so.

## When something is wrong

- **Everything waits for me:** the reviewer gave no verdict. See the step "Claude reviews the video"; usually the Claude sign-in or its limit.
- **Everything is rejected, "licences.yaml was to be looked at again":** read the pages, correct the file, set a new `review_by`.
- **A limit is too strict:** change it in `config.yaml` in a pull request; the dry run there shows what it does to the newest video.
- **No watch time:** the sign-in lacks `yt-analytics.readonly`; views still come.

The code can't hear Telugu as a person does. It finds missing, cut off and unintelligible lines; whether a word sounds beautiful only a listener can tell.
