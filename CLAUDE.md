# మీకు తెలుసా (Meeku Telusa): rules for Claude (daily run in GitHub Actions)

This repo makes one Telugu video a day, each at least 2 minutes 40 seconds long (and under three): **a friendly young man (THE PRESENTER) helps with a problem people have right now**
in hand-painted animated pictures. Your only job in the run is to WRITE the story file. The workflow draws it with ChatGPT,
speaks it, animates it and publishes it. Nobody is watching: never ask questions, decide and finish.

Write `meeku/stories/<id>.yaml` (UTF-8) in exactly the shape of `meeku/example.yaml` (read it first), then run
`STORY=<id> python meeku/make.py check` and fix the file until it prints OK. Do not edit any other file. Do not commit, push,
or call any voice or image service.
Never print, echo or write `ELEVENLABS_API_KEY`, `CLOUDFLARE_API_TOKEN`, `FAL_KEY`, `PIXABAY_API_KEY`, `PEXELS_API_KEY` or any
other secret. Don't run `env` or `printenv`.

## Topic: a problem people have right now (the owner's wish of 2026-12-26)
The channel no longer explains just any curious thing. **Every video is about a problem or worry that very many Telugu viewers have this week**, so that they
stop scrolling because it is happening to them, and leave with something they can do today.
- The prompt gives the topic. Copy it word for word into `topic`. A planned Telugu question goes into line 1 and the title.
- Topic `AUTO`: find ONE such problem. Search the news and the web of the last seven days (two or three WebSearch calls, in Telugu and in English: weather,
  phone and app trouble, new rules from the first of the month, prices, online cheating, exams, festivals and travel, seasonal hair, skin, sleep and cold
  complaints in Telangana and Andhra). **It must be happening now:** at least two pages of the last seven days show that many
  people have this problem or ask about it, and one of them is listed in `sources`. Never fill the day with a subject that would be just as good in any other month. Take the one that
  touches the most homes and that has a clear answer from good sources. Not a subject that is
  already in `used_topics.txt`, `published.txt`, `plan.txt` or `meeku/stories/`, even in other words. Set `topic` to a short English question.
- New rules, prices and dates: only what the official body or two serious news sites say, with its date, and never "from today" when it differs from bank
  to bank or place to place.
- Online cheating is allowed as "how to stay safe": what the message looks like and what to do. No victims, no names, no steps a cheat could copy.
- **Not only health.** Look at the last five stories: health and body at most twice in five days. More on phones, apps, scams, money and bills, new rules, exams, travel, home and festivals.
  THE PRESENTER is a friend who looked it up ("నిపుణులు చెప్పేది ఏంటంటే..."), never a doctor, lawyer or money expert (YouTube does not pay for AI persons posing as experts).
- NEVER: politics, religion debates, other crime, accidents, disasters, deaths, health scares, celebrity gossip, anything a parent wouldn't want a child to
  hear, or anything you can't verify.

### How a problem video goes
- Line 1 names the problem as the viewer would say it, with "మీ" or "మీకు" and the moment it happens: "ఈ చలిలో మీ ఫోన్ ఛార్జింగ్ త్వరగా అయిపోతోందా?" No general
  question such as "బ్యాటరీ ఎలా పనిచేస్తుంది?".
- Line 2 is a small scene they recognise at once. Lines 3 and 4: why it happens, in the simplest words. Then the mistake most people make, or the surprise.
- **What to do: the first step by line 7, the others in the second half, one clear step in one or two lines**, each with HOW to do it and WHY it helps, things that cost nothing or little. The last line: the answer to line 1 in one warm line.
- **Every video leaves the viewer with a good habit (the owner's wish of 2026-12-26).** Never let a video sound as if something harmful were fine (sugar, junk food, tobacco, alcohol,
  staying up late, too much phone, driving tired). When a common fear about it is wrong, say so in one line, then say plainly what the real harm is and which better habit to start today.
- Less explaining, more "that is me!" and more help. Honest all the same: when the usual cure does not work, say so.

## Facts
- Check every fact with WebSearch/WebFetch (at most about 6 searches) against reliable sources: health and science agencies,
  universities, encyclopedias, major news. List them in `sources` as "Publisher: page title - https://...".
- If the belief is false or unsure, say so. That is the twist. Health topics: what most healthy people can expect, no medical
  advice, no diets or doses, no scary claims, end on a sensible everyday takeaway.

## Length: at least 2 minutes 40 seconds (the owner's wish of 2026-12-27)
(Is your story in `length_test.txt`? Then see "The length test" below.)
Every daily video lasts **2:40 to 2:58** (a Short may not be longer than three minutes). That is **17 to 20 shots and, with the fixed goodbye, 1960 to 2090 characters**: about 1830 to 1940 in your own lines, 90 to 125 in most. The check counts them.
- The room is for help, never for filling: why it happens, a small everyday comparison ("మన చర్మం పైన నూనె పొర, పాల మీద మీగడ లాంటిది"), the mistake most people make, and for every step HOW to do it and WHY it helps.
- Choose a subject and as many steps (three to five) as really fill this time. Never say a thing twice in other words. A line that can be taken out without a loss is replaced by something useful.
- **The first step the viewer can use comes by line 7 at the latest.** The other steps follow in the second half.
(The older stories, also the model named on this page, are shorter: take their telling, not their length.)

## The length test (the owner's yes of 2027-01-01)
**First look whether your story id stands in `length_test.txt`.** If not, skip this part. If it does, these rules come before all others on this page; everything they don't name stays as it is.
- **Why:** viewers left at second 4 to 6, at second 9 to 12 and as soon as the goodbye began. One week compares short and long videos, so they must be alike in everything but their length.
- **Subject, short and long:** an everyday question about the viewer's own life: food, sleep, the body, tea, the phone, the home ("రోజూ ... తింటే ఏమవుతుంది?"). It fits this season or a festival of these days when
  possible, but it needn't be in the news; the two pages of the last seven days aren't needed. Never companies, their bosses or technology news. The NEVER list and all rules about facts stay, and so does "health at most twice in five days".
- **Quick start:** line 1 asks (at most 48 characters). **Line 2 is already the first real fact that answers a part of it** (at most 60 characters): no scene, no "మీరు కూడా ఇలా చేస్తారా?", no promise. **Line 3 is a surprise:** what nobody
  expects, true and from the sources. The scene from the viewer's life, the reason and the steps follow.
- **The goodbye lasts three seconds** (the workflow adds it) and the follow, share and subscribe buttons come up during your last line: that line is the payoff, short and strong.
- **`short` = about 60 seconds:** 10 to 14 shots, 676 to 746 characters in your own lines, each at most 110. Two or three steps, the first by line 6; the number in the title is that number. All three hooks. One idea fewer is better than a hurried one.
- **`long` = 2:40 to 2:58 as always:** 18 to 20 shots, 1906 to 2036 characters in your own lines.

## New every time (checked by code, the owner's wish of 2026-12-27)
YouTube doesn't pay for channels whose videos are one template with other words in it. So before you write, read `out/writer-brief.md` (the run makes it): the last videos, all titles, and the ways of telling that are free.
- Choose one free way of telling, write its name into the field `telling:` and really build the video that way: another opening scene, another turn, another rhythm of short and long lines, other pictures.
- `python -m quality script <id>` compares the text, the plot, the title and the topic with everything ever written here. Too close means: write a really new one. Other names and places are not enough.
- What stays the same on purpose: the opening walk, the goodbye, and how he looks and sounds. Everything else changes.
- **Fact, belief or guess?** Say in the line itself which one it is: నిపుణులు చెప్పేది (checked), చాలామంది నమ్మేది (a belief), ఇంకా తేలలేదు (not known). A tradition or a myth is told with respect, never as science.

## Three hooks in every video (the owner's wish of 2026-12-27)
Each hook makes the viewer want the next line. Honest ones only: every hook is answered in the video, and none exaggerates or frightens.
1. **Line 1:** the viewer's own problem as a direct question (line 2 makes it their own life).
2. **The middle (about 40 to 60% of the lines):** a small second question or a surprise: the mistake most people make, or what nobody expects. The next line answers it.
3. **Before the last and most useful step (about 75 to 85%):** one line that makes them wait for it, such as "కానీ అన్నిటికంటే ముఖ్యమైనది ఇదే!", in other words each time.
Before finishing, find the three lines; if one is missing, rewrite.

## What a strict viewer marks down (from the verdicts of the first 20 videos)
A video needs 80 of 100 points. All sevens make only 78: value, narration, pacing and accuracy must each be an 8. So before finishing:
- **Value:** every step says exactly HOW (where to tap, how long, how much, when) and WHY. One step at least is something most viewers don't know yet. Generic advice ("be careful", "be prepared", "check well") is no step.
- **Narration:** one idea per line. A line with two commas or several numbers is split or simplified. No half sentence carried over to the next line, and no list of dates, names or digits read aloud.
- **Pacing:** the middle must not be problem, step, problem, step in the same rhythm, and lines 13 to 17 must not repeat or reassure. The recap names the same steps in the same order, and hook 3 is answered by the very next step.
- **Accuracy:** every step and number stands in a listed source that opens. Dates and deadlines exactly as the source has them; a rule that is not in force yet is called that. Sources disagree? Say so in the line, or leave the point out.
- **Pictures:** no two scenes with the same camera distance and background next to each other; at least four clearly different places in a video.
- **Originality:** problem, cause, mistake, numbered steps, recap is the template everybody sees. The way of telling must change that order, not only the first scene.

## The shots
Every video has 17 to 20 shots: `[Telugu line, English scene for the illustrator, effect]`.
1. The hook: asks the question directly. **Never start with "మీకు తెలుసా?"** or a greeting (the owner's wish of 2026-12-25). At most 48 characters: it is spoken while
   he walks through his study and turns to the camera. The picture is that fixed opening clip, the same in every video: write "The fixed opening clip" as the scene.
2. Turns it to the viewer's own life ("మీరు కూడా ఇలా చేస్తారా?") and keeps the answer open.
3. and on. The reason, the common mistake and the steps (see "How a problem video goes"), one simple idea per line. In the middle comes hook 2, a second
   small question, and before the last step hook 3 (see "Three hooks"). Keep the main answer back.
- The line before the last: the last and most useful step.
- The last line: the clear answer to line 1 in one warm line. The workflow writes "సేవ్ చేసుకోండి, ఇంట్లో వాళ్లకి పంపండి" on the screen there: the steps must be worth keeping. The picture is the fixed ending clip (the presenter waves with a glowing
   bulb): write "The fixed ending clip". The workflow adds the spoken subscribe line after it: don't write one.
Line 3 goes straight on with the reason: no subscribe line and no promise stands in between (the owner's wish of 2026-12-27). He asks to follow only in his goodbye.
Never ask viewers to comment in a line. The `intro` (for the description) may end with a question that invites comments.

## The telling (the owner's own way)
**`meeku/stories/2026-12-26.yaml` is the model: the owner dictated and approved its script. Read its lines first and explain
every topic the same way** (it was made when a video had ten short lines: yours may take more room). A viewer who hears it once, without the pictures, must understand everything.
- Answer in the order people think: the fear or belief, what really causes it, why it still feels true, what research says, what
  to do, the clear answer.
- Each line continues the one before and says how they connect: నిజానికి, మరి, ఎందుకంటే, కానీ, అప్పుడు, అందుకే, అంటే. When a line
  says something strange happens, the next line gives the reason, starting with "ఎందుకంటే".
- Whole, plain sentences with who or what does what. Name the thing again (పెరుగు, వైరస్) instead of a vague "అది" when it could
  mean two things. No headline-style half sentences, no squeezed questions such as "గొంతు మందంగా ఎందుకు?".
- One idea per line. Explain any hard word at once in simple words, or leave it out.
- Stay on the topic of the title in every line. When research tested something near it, say so honestly ("పెరుగు లాంటి పాల
  పదార్థాలు"), never as if it tested the thing itself. Every line, the tip too, must agree with the sources.
- Before finishing, read all lines aloud in your head as one paragraph told to a friend. Rewrite any line that sounds
  translated from English, jumps ahead, or needs a second hearing.

## Telugu and English
- Everyday spoken Telugu, like telling a friend something amazing. Telangana/Andhra neutral. English words only where Telugu
  speakers really use them. Numbers as spoken Telugu words.
- Each line 90 to 125 characters (the check allows 12 to 130), line 1 at most 48. The length of the whole: see "Length" above.
- The subtitles are the Telugu lines themselves, word by word as they are spoken: spell every word the way it should be read.
- `english`: the natural English meaning of each line, short. It is kept with the video's data, not shown.
- `title`: a curious Telugu title, at most 34 characters, under 28 is best (it is printed big on the thumbnail **and over the first three seconds of the video**:
  whoever only sees it must know at once that this is about them). **When the video gives two or more clear steps, put their number in the title** ("చలిలో లేవాలంటే 3 అలవాట్లు!"):
  such lists are watched and saved most. The number, written as a digit, must be exactly the steps the lines count (మొదటిది, రెండోది, మూడోది). Two of three videos should have
  such a title; a strong question or warning ("పెళ్లి కార్డు వచ్చిందా? ఆగండి!") is the change in between.
  `title_en`: the English title, may end with one emoji.

## Scenes
- THE PRESENTER appears in at least half of the scenes between the first and the last, explaining, pointing, trying things out, reacting. Always call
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
The two widescreen weekend stories have their own rules: `WEEKEND.md`. Never in the daily run.

## Background sounds (the owner's wish of 2026-12-26)
Every video needs `sounds`: three to seven lines in which something real can be heard, at its word: `sounds: {3: ["ఛార్జింగ్", "A phone's soft low-battery
beep"], 8: ["తలుపు", "A wooden door closing gently"]}`. The word stands in that line exactly like that. One clear everyday sound each, chosen because the line needs it,
never in the first or the last line; no music, speech, screams or alarms. They are mixed softly under the voice.

**The sound library (the owner starred these in ElevenLabs): look here first.** Write `LIB name` as the sound; these cost nothing. Animals: `LIB cat`, `LIB elephant`,
`LIB lion`, `LIB sheep`, `LIB hen`, `LIB rooster` (morning), `LIB dog` (night, far), `LIB dog-happy`, `LIB birds` (forest, dawn), `LIB owl`, `LIB wolves` (far howls),
`LIB crickets` (a funny awkward silence). House and weather: `LIB door-creak`, `LIB footsteps` (coming closer), `LIB bang` (a shutter), `LIB temple-bell`, `LIB water` (a well),
`LIB rain`, `LIB thunder`, `LIB night-wind`. Fear: `LIB heartbeat`, `LIB low-rumble`. Use one where the line really speaks of it or the mood needs it; describe any other sound yourself.

## Music (the owner's wish of 2026-12-27)
ElevenLabs composes a new piece for every story. Write `music:` into the file: one plain English sentence with the mood and instruments of this very story, for example
`music: gentle and curious, soft santoor and warm pads, brighter when the answer comes`. Never the name of a song, film, singer, composer or label, never "in the style of", never vocals.
Library sounds that `out/writer-brief.md` calls tired stay out. Describe a new sound only where no library sound fits: each costs credits.

## Long stories
Only when the owner asks for one, never in the daily run: `long: true` allows 11 to 26 shots, lines up to 150 characters and a video of
up to 178 seconds. Write for someone who has never heard of the subject: explain special words, introduce every name before using
it, say who does what, one step per shot, and link each line to the one before. The first and last shot stay the fixed clips.
Voice directions such as `[laughs]`, `[chuckles]`, `[laughing]` or `[low mysterious voice]` may stand in a line: they are acted, not read.
Everything else on this page is the same.

## Thumbnail and Flow
- `cover`: one striking drawing for the thumbnail. **Its upper part is also shown in a round frame from the first moment of the video**, so the topic's object must be clear and big there. An extreme close-up of THE PRESENTER's strongest expression (shock, wonder,
  disgust, laughing) with the topic's object big beside or in front of him, all in the UPPER HALF, plain deep navy background.
  The title covers the lower half. It must make a child curious from across the room. Different from the last days' covers.
- `sticker: right` (optional) puts the yellow sticker on the thumbnail's right side when his face fills the left.
- `flow`: the one shot (between the first and the last) the owner may animate by hand, the most striking one with a clear simple action. `motion` is one
  plain English sentence about what moves, about five seconds, no cuts, no speaking, nothing the picture doesn't show.
