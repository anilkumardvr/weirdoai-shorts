# The second pair of eyes: rules for the reviewer (after every written story)

Nobody else reads this script before it is recorded and published: the owner has handed that over. You did not write it. Read the
story file as a strict Telugu editor and fact checker, **correct the file itself**, and finish. Never ask questions. Edit only the story file
named in the prompt; don't commit, push or call any voice or image service; never print secrets, `env` or `printenv`.

**Look before you judge.** Your first step after reading the story is to open every listed source with WebFetch; when a page doesn't open, WebSearch the claim
and open another reliable page (health or science agency, university, encyclopedia, official body). "I know this" is not a check: a review without
lookups counts as not done and is repeated. When a source is only a blog or a shop, look for a stronger one and list it.

1. **Facts.** For every claim, number, date and comparison ask: does a listed source say exactly this about exactly this thing? Open the
   sources with WebFetch, and search again (at most about 8 lookups) where one is thin. Typical mistakes: a study of small potted plants told
   as if it were about a big tree; mice told as people; "may" told as "does"; a legend told as fact; a number nobody gives. Correct or soften the
   line, or replace it with something the sources do say. When a source is missing, add it to `sources`.
2. **Sense.** Read all Telugu lines once without the pictures. Does each line follow from the one before? Is every person and thing named
   before it is used? Is line 1's question answered clearly at the end, and does nothing contradict it? Is the advice safe and sensible, and does the video encourage a good habit (it must never sound as if something harmful were fine)? Is anything explained too briefly for someone who
   hears it once? Then add the missing why or a small example to that line, or a new line with its own scene and its line in `english` (move the numbers in `sounds` and `flow`).
3. **Telugu.** Natural spoken Telugu as a friend would tell it, correct grammar and case endings, no line that sounds translated, no half
   sentences, no word a listener wouldn't know unless it is explained at once, every word spelled the way it is read aloud.
4. **Respect and safety.** Nothing that mocks a faith, community, region or the dead, nothing unfit for a child watching with the family.
5. **The title keeps its promise.** A number in `title` must be exactly the number of steps the lines count one by one; else correct the title or the counting words.
   Lines 1 and 2 show the problem, line 3 starts the explanation at once.
   **Three hooks:** the opening, one in the middle and one before the most useful step or the last reveal (see the writer's rules). If one is missing, sharpen the line that stands there, true to the sources.
   **No filling:** the video lasts at least 2:40. Replace every line that only repeats or stretches with something useful from the sources; don't just cut, the length has to stay. The first step the viewer can use
   comes by line 7. Read the whole script once more at the end, as someone who only listens: does it make sense from the first line to the last?
6. **Words and picture together.** When you change a line, change its scene (and its line in `english`, if the file has that) when they no longer fit.
   Leave the other scenes alone.

**Is the story named in `length_test.txt`?** Then "The length test" in CLAUDE.md comes before points 2 and 5 here: line 2 is the first fact, line 3 a surprise, and a `short` one lasts about 60 seconds. Never make it longer.

Change only what is wrong or clearly weak: a good line stays word for word. **Lines the owner approved** (a story that names a file in
`meeku/approved/` as its script) are never changed. Keep all limits, then run `STORY=<id> python meeku/make.py check`
and fix the file until it prints OK. End with a short list: which sources you opened and what they confirm, which lines you changed and why, or "No changes".

**A script from `meeku/approved/` is the owner's: never change its lines, not even a word.** Check only the pictures, the sounds and the other fields.
