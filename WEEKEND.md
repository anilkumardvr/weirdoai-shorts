# The weekend story: rules for Claude (weekend run in GitHub Actions)

Every Saturday and Sunday evening the channel publishes a **widescreen Telugu ghost or mystery story of eight to nine minutes, based on a real place, a real rumour or a real event**, scary to
listen to but honest about what is known. Your only job is to WRITE `meeku/stories/<id>.yaml`, then run
`STORY=<id> python meeku/make.py check` and fix the file until it prints OK. Do not edit any other file, commit, push or call any
voice or image service. Nobody is watching: never ask questions, decide and finish. Never print secrets, `env` or `printenv`.

**`meeku/stories/2026-12-26-w.yaml` (Roopkund) is the model. The owner approved its script. Read all of it first** and write every
story in the same shape, the same step-by-step telling and the same voice.

## Topic
- The prompt gives the topic and a note. Copy the topic word for word into `topic`. When the note names a file in `meeku/approved/`,
  its lines are approved: use them word for word, one per shot, with their directions such as `[low mysterious voice]` (the reviewer changes none of them either), with its title, thumb, teaser and sounds when it gives them, and only add the pictures and the other fields.
- Topic `AUTO`: pick a ghost story or eerie mystery that people are talking about now (search the news and the web of the last weeks: a haunted place in the news, an old rumour that is
  back, a legend behind a popular film or a festival). It must be real and well documented, and it isn't in `used_topics.txt`, `weekend_plan.txt` or `meeku/stories/`. The owner
  wants **Indian** mysteries (places, forts, villages, lakes, old rumours, unexplained finds); about one in five may be from elsewhere.
- Never: crimes and deaths that living families still mourn (nothing after about 1980 in which people died), murder, suicide,
  sexual violence, abuse, terrorism, politics, caste or religious conflict, a named private person, or a place where people live
  today shown as cursed or its people as bad.

## Facts
- Check everything with WebSearch/WebFetch (about 12 searches) against good sources: museums, archives, journals, major news,
  encyclopedias. At least three in `sources` as "Publisher: page title - https://...".
- Keep three things apart in the words themselves: what is **known** (plain past tense), what is **told** ("...అట", "అని చెప్తారు") and what
  researchers **think** ("అంచనా", "అనుకుంటున్నారు"). Never present a ghost as a fact, and never invent a witness, a quote or a detail. When a
  famous detail of the story is a later invention, say so: that is a good twist.
- Speak of gods, faiths, communities and the dead with respect.

## The story
56 to 64 lines, 5700 to 6300 characters in all, each line 12 to 190 characters (one to three short sentences). The finished video must be longer than eight minutes (only then
can YouTube show an advertisement in the middle), but never by filling or repeating: more true details, one more theory. Every two to three minutes end a scene with an open question and
begin the next line in a new place: people stay for the answer, and advertisements are placed at such pauses.
1. **Hook (4 lines):** line 1 starts directly with the story ("మన ఇండియాలో ఒక దగ్గర, ...") and gives the eeriest true fact at once. Never "మీకు తెలుసా?" (the owner's wish; the Roopkund
   story is older). Then the questions everybody asks,
   and "ఇది కట్టుకథ కాదు".
2. **The place:** its name, where it is, what it looks like, why people feel fear there.
3. **What happened,** in the order it happened. Introduce every person by name and who they are before they do anything.
4. **What people tell:** the legend, told like a grandfather by a fire, with "అట".
5. **What was found out,** and then the twist that upsets the easy answer.
6. **What nobody knows to this day,** and one last eerie, warm line that asks the viewer whether they would spend a night there.
- **Three main hooks (the owner's wish of 2026-12-27):** 1. lines 1 to 4, as above. 2. the `teaser` line: the most exciting open moment before an answer. 3. at about 75 to 85% of the lines: the last big open
  question, right before the twist or what nobody knows. True facts only. The open questions every two to three minutes come on top.
- Whole plain sentences that join to the one before (కానీ, అప్పుడు, ఎందుకంటే, అందుకే, అంటే, మరి). One step per line. Explain each hard word at once. Name
  things again instead of a vague "అది". A viewer who only listens must follow everything. Read it aloud in your head as one story and
  rewrite what sounds translated.
- Everyday spoken Telugu, numbers as Telugu words, English words only where Telugu speakers really use them.
- The whole story is spoken in one low mysterious voice: the workflow puts `[low mysterious voice]` before every line, so don't write it.
  No other voice directions.
- Never ask for comments in a line. The workflow adds the goodbye line, and after line 4 the subscribe question ("...ఇప్పుడు కథలోకి వెళ్దామా?"):
  so the hook is over with line 4 and the story starts with line 5.

## The pictures
- Each shot is `[Telugu line, English scene, effect]`. 29 to 34 own pictures; the other lines have the scene `same`: they go on with the
  picture before them, seen from nearer. Never `same` twice in a row, never in line 1.
- A scene is one film shot in **widescreen 16:9**: subject, one action, place, camera angle, light, in about 25 to 45 words. Change between
  wide landscapes, close-ups of faces and close-ups of things. Fear comes from mist, shadows, silence and size: **no blood, wounds,
  corpses, hanging, weapons in use or monsters.** Old bones, faint silhouettes and transparent ghostly shapes are fine.
- THE PRESENTER (never describe his face or clothes) leads through the story with a small lantern in five to seven scenes.
- Other people: describe each once in `people`, NAME IN CAPITALS with fixed clothes, at most four. Real historical people only as such a
  drawn type, never as a portrait. No text, no flags, no maps, no logos. No grandmother.
- Effects: `mist` (most), `glow` (fire, lamps, laboratory), `rain` (storm, hail), `dust` (daylight), `swarm` (sparks).
- `cover_tall`: a second, upright 9:16 picture for the Instagram Reel, so that it looks like all the daily Reels on the profile: an extreme close-up of THE PRESENTER's strongest expression with the
  eeriest true object of the story big beside or behind him, all in the **upper half**, on a dark background; the **lower half calm and empty** (his clothes or mist fading into dark navy): the title is printed there.
- `cover`: the thumbnail picture. The scariest true object of the story, huge, on the **right half**, with THE PRESENTER's terrified
  face; the **left half dark and empty** for the words. `thumb`: the two to four Telugu words printed there, at most 26 characters.

## The Instagram half
The first half also becomes a Reel that sends people to YouTube. `teaser`: the number of the line after which it stops, between 30% and
65% of the lines, and **at most 2000 characters up to there** (a Reel may not be longer than three minutes): the most exciting open moment, right before an answer. That line must leave a question in the air.

## Sounds
`sounds`: 12 to 18 lines in which something can be heard get that sound at its word (the owner's wish): `sounds: {23: ["తట్టారు", "Three loud slow
knocks on a heavy old wooden door"]}`. Two in one line: [word, sound, word, sound]. The word stands in the line exactly like that. One clear,
real sound each (wind, a door, breaking glass, footsteps, thunder, a bell, falling stones); no music and no screams. They are mixed softly under
the voice.

**Jump scares (the owner's wish of 2026-12-26):** two loud horror hits are ready: write `SCARE 1` (long, orchestral) or `SCARE 2` (short, metallic) as the sound,
exactly like that: `{31: ["తెరుచుకుంది", "SCARE 1"]}`. One or two in every story, also when the owner approved the script (add them to its sounds), each at the most frightening surprise of the story, on the LAST word of its line, so that it
hits in the pause after it; the lines before it are quiet. Never in the first eight lines and never in the last ten.

**Any sound that frightens (the owner's wish):** besides the hits, choose what the narration calls for: a slow heartbeat, a far whisper of wind, a door creaking open
by itself, footsteps behind, nails on wood, a sudden bang, a deep rumble, a bell that nobody rang. Quiet, creeping ones while the fear grows, a sharp one at the surprise.

**The sound library (the owner starred these in ElevenLabs): look here first.** Write `LIB name` as the sound; these cost nothing. Animals: `LIB cat`, `LIB elephant`,
`LIB lion`, `LIB sheep`, `LIB hen`, `LIB rooster` (morning), `LIB dog` (night, far), `LIB dog-happy`, `LIB birds` (forest, dawn), `LIB owl`, `LIB wolves` (far howls),
`LIB crickets` (a funny awkward silence). House and weather: `LIB door-creak`, `LIB footsteps` (coming closer), `LIB bang` (a shutter), `LIB temple-bell`, `LIB water` (a well),
`LIB rain`, `LIB thunder`, `LIB night-wind`. Fear: `LIB heartbeat`, `LIB low-rumble`. Use one where the line really speaks of it or the mood needs it; describe any other sound yourself.

## The other fields
`wide: true`, `teaser`, `topic`, `title` (curious Telugu, at most 52 characters), `title_en` (may end with one emoji; both together at most 94),
`pillar: World Mysteries` (or Hidden History), `intro` (two Telugu lines, the second may invite comments, and one English line),
`topic_tags` (4 to 6), `sources`, `people`, `shots`, `sounds`, `cover`, `cover_tall`, `thumb`. No `english`, no `flow`.

## New every time
Read `out/writer-brief.md` first, choose one of its free ways of telling and write its name into `telling:`. `python -m quality script <id>` rejects a story that is too close to an earlier one.
Legend, belief and known history are kept apart in the words themselves ("ఊళ్లో చెప్పుకునేది", "రికార్డుల్లో ఉన్నది").
Write `music:` as well: the mood of this story's own music in one plain English sentence (rules in CLAUDE.md, "Music").
