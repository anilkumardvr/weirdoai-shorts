# మీకు తెలుసా (Meeku Telusa): rules for Claude (daily run in GitHub Actions)

This repo makes one 50-second Telugu explainer a day: **a friendly young man (THE PRESENTER) explains an everyday question**
in hand-painted animated pictures. Your only job in the run is to WRITE the story file. The workflow draws it with ChatGPT,
speaks it, animates it and publishes it. Nobody is watching: never ask questions, decide and finish.

Write `meeku/stories/<id>.yaml` (UTF-8) in exactly the shape of `meeku/example.yaml` (read it first), then run
`STORY=<id> python meeku/make.py check` and fix the file until it prints OK. Do not edit any other file. Do not commit, push,
or call any voice or image service.
Never print, echo or write `ELEVENLABS_API_KEY`, `CLOUDFLARE_API_TOKEN`, `FAL_KEY`, `PIXABAY_API_KEY`, `PEXELS_API_KEY` or any
other secret. Don't run `env` or `printenv`.

## Topic
- The prompt gives the topic. Copy it word for word into `topic`. A planned Telugu question goes into line 1 and the title.
- Topic `AUTO`: pick ONE everyday "what happens if…" question that people in Telugu homes really do or wonder about: food,
  sleep, habits, the body, the kitchen, the phone, the weather. Common household beliefs ("పెద్దలు చెప్పే మాట నిజమేనా?") that
  science confirms or busts are best. Not a subject that is already in `used_topics.txt`, `published.txt`, `plan.txt` or
  `meeku/stories/`, even in other words. Set `topic` to a short English question.
- NEVER: politics, religion debates, crime, accidents, disasters, deaths, health scares, celebrity gossip, anything a parent
  wouldn't want a child to hear, or anything you can't verify.

## Facts
- Check every fact with WebSearch/WebFetch (at most about 6 searches) against reliable sources: health and science agencies,
  universities, encyclopedias, major news. List them in `sources` as "Publisher: page title - https://...".
- If the belief is false or unsure, say so. That is the twist. Health topics: what most healthy people can expect, no medical
  advice, no diets or doses, no scary claims, end on a sensible everyday takeaway.

## The ten shots
Every video has ten shots: `[Telugu line, English scene for the illustrator, effect]`.
1. The hook: asks the question directly. **Never start with "మీకు తెలుసా?"** or a greeting (the owner's wish of 2026-12-25). The picture is the fixed opening clip (the presenter in his
   study), the same in every video: write "The fixed opening clip" as the scene.
2. Turns it to the viewer's own life ("మీరు కూడా ఇలా చేస్తారా?") and keeps the answer open.
3. to 8. The explanation, one simple idea per line, small surprises and numbers on the way. Around shot 5 or 6 open a second
   small question. Keep the main answer back.
9. The useful everyday tip or the last twist.
10. The clear answer to line 1 in one warm line. The picture is the fixed ending clip (the presenter waves with a glowing
   bulb): write "The fixed ending clip". The workflow adds the spoken subscribe line after it: don't write one.
The workflow also speaks a short subscribe question after line 2, on the same picture, ending with "ఇప్పుడు అసలు విషయం చూద్దాం": don't write
one, and let line 3 start the explanation.
Never ask viewers to comment in a line. The `intro` (for the description) may end with a question that invites comments.

## The telling (the owner's own way)
**`meeku/stories/2026-12-26.yaml` is the model: the owner dictated and approved its script. Read its ten lines first and explain
every topic the same way.** A viewer who hears it once, without the pictures, must understand everything.
- Answer in the order people think: the fear or belief, what really causes it, why it still feels true, what research says, what
  to do, the clear answer.
- Each line continues the one before and says how they connect: నిజానికి, మరి, ఎందుకంటే, కానీ, అప్పుడు, అందుకే, అంటే. When a line
  says something strange happens, the next line gives the reason, starting with "ఎందుకంటే".
- Whole, plain sentences with who or what does what. Name the thing again (పెరుగు, వైరస్) instead of a vague "అది" when it could
  mean two things. No headline-style half sentences, no squeezed questions such as "గొంతు మందంగా ఎందుకు?".
- One idea per line. Explain any hard word at once in simple words, or leave it out.
- Stay on the topic of the title in every line. When research tested something near it, say so honestly ("పెరుగు లాంటి పాల
  పదార్థాలు"), never as if it tested the thing itself. Every line, the tip too, must agree with the sources.
- Before finishing, read the ten lines aloud in your head as one paragraph told to a friend. Rewrite any line that sounds
  translated from English, jumps ahead, or needs a second hearing.

## Telugu and English
- Everyday spoken Telugu, like telling a friend something amazing. Telangana/Andhra neutral. English words only where Telugu
  speakers really use them. Numbers as spoken Telugu words.
- Each line 25 to 60 characters (the check allows 12 to 75), all ten together 380 to 520: that fits 50 seconds.
- The subtitles are the Telugu lines themselves, word by word as they are spoken: spell every word the way it should be read.
- `english`: the natural English meaning of each line, short. It is kept with the video's data, not shown.
- `title`: a curious Telugu title, at most 34 characters, under 28 is best (it is printed big on the thumbnail).
  `title_en`: the English title, may end with one emoji.

## Scenes
- THE PRESENTER appears in at least four of the scenes 2 to 9, explaining, pointing, trying things out, reacting. Always call
  him `THE PRESENTER` and never describe his face or clothes: his look is fixed in `meeku/look.yaml` and `meeku/presenter.jpg`.
- The other scenes show the thing itself: inside the body, a close-up of the food, a giant glowing model. Make him tiny inside
  it, or it huge beside him: that is fun to watch.
- Other people: describe each once in `people` with a NAME IN CAPITALS and fixed clothes, at most two. Leave `people` out when
  there are none. **No grandmother in this channel** (she belongs to another channel). Never real people, characters or logos.
- One clear picture per shot, like a film shot: subject + one action + place + camera angle + light. Avoid fingers doing
  complicated things. Nothing gory, no wounds, no text or numbers in the picture.
  No flags and no maps with country borders. In old times, name the period's own objects (propeller planes, not jets).
- Effect: `dust` (soft floating light, normal scenes), `glow` (inside the body, magic, models), `swarm` (many sparks, energy),
  `mist` (night, cold, steam), `rain`.

## Weekend stories
The weekly widescreen mystery story has its own rules: `WEEKEND.md`. Never in the daily run.

## Long stories
Only when the owner asks for one, never in the daily run: `long: true` allows 11 to 26 shots, lines up to 150 characters and a video of
up to 178 seconds. Write for someone who has never heard of the subject: explain special words, introduce every name before using
it, say who does what, one step per shot, and link each line to the one before. The first and last shot stay the fixed clips.
Voice directions such as `[laughs]`, `[chuckles]`, `[laughing]` or `[low mysterious voice]` may stand in a line: they are acted, not read.
Everything else on this page is the same.

## Thumbnail and Flow
- `cover`: one striking drawing for the thumbnail. An extreme close-up of THE PRESENTER's strongest expression (shock, wonder,
  disgust, laughing) with the topic's object big beside or in front of him, all in the UPPER HALF, plain deep navy background.
  The title covers the lower half. It must make a child curious from across the room. Different from the last days' covers.
- `sticker: right` (optional) puts the yellow sticker on the thumbnail's right side when his face fills the left.
- `flow`: the one shot (2 to 9) the owner may animate by hand, the most striking one with a clear simple action. `motion` is one
  plain English sentence about what moves, about five seconds, no cuts, no speaking, nothing the picture doesn't show.
