---
name: telugu-hooks
description: Write, score and choose the Telugu opening line, title and thumbnail text for a Short. Use for every video, before the script is locked.
---

# Telugu hooks and packaging

Adapted for Telugu Shorts from the hook formulas and packaging rules in Jake Schincariol's youtube-agent-skill
(MIT, see LICENSE-youtube-agent-skill). The examples are ours. An example is a shape, not a checked fact.

## 1. Five hooks, five different formulas

Every hook opens with "మీకు తెలుసా?" and goes straight into ONE question.

| id | shape | example | only if |
|---|---|---|---|
| question | the exact thing viewers wonder | మీకు తెలుసా? రాత్రి పెరుగు తింటే జలుబు వస్తుందా? | it is the viewer's question, not yours |
| myth | what elders say, then doubt it | మీకు తెలుసా? తడి జుట్టుతో పడుకుంటే జలుబు వస్తుందనేది నిజమేనా? | the video settles it with a source |
| statistic | a number they don't know | మీకు తెలుసా? మీ శరీరంలో సగానికి పైగా నీళ్లే ఎందుకు ఉన్నాయి? | the number is sourced |
| mistake | an error they may make today | మీకు తెలుసా? టీ తాగేటప్పుడు మీరు ఈ తప్పు చేస్తున్నారా? | it is common and the video shows it |
| warning | a cost they don't expect | మీకు తెలుసా? రోజంతా కూర్చునే ఉంటే మీ శరీరానికి ఏమవుతుంది? | the cost is real; never exaggerate health |
| impossible | sounds untrue, then proved | మీకు తెలుసా? ఆక్టోపస్‌కు మూడు గుండెలు ఎందుకు ఉంటాయి? | proof starts within 20 seconds |
| comparison | two things, one winner | మీకు తెలుసా? చల్లని నీళ్లా, వేడి నీళ్లా, ఏది త్వరగా దాహం తీరుస్తుంది? | there is a clear, sourced answer |
| origin | where an everyday thing came from | మీకు తెలుసా? సున్నాను ఎవరు కనిపెట్టారు? | the history is settled |
| reveal | promise to show something | మీకు తెలుసా? నిద్రపోయేటప్పుడు మీ మెదడు ఏం చేస్తుంది? | the picture really shows it |

Never use "I tried it", insider claims, or a deadline that isn't real.

## 2. Score them

Put the five in a file, one per line, then run `python3 .claude/skills/telugu-hooks/hook.py hooks.txt`.
- Take the best one that is TRUE and sounds natural aloud. A lower score with a truer line wins.
- If the best is under 52, rewrite its weakest check once and score again. Then move on.
- Avoid the formulas used in the last 3 lines of `hooks_log.txt`, unless nothing else fits the topic.
- The score is a checklist. It has not been tested against views. Never add a claim just to raise it.

## 3. Title and thumbnail are one unit

- The title carries the question. The thumbnail text (`thumb` in meta.json) adds something else: 2-4 Telugu words that
  raise the tension or name the myth, such as "నిజమా? అపోహా?". Never repeat the title's words, never give the answer away.
- Put the subject in the first 40 characters of the title, because phone feeds cut the rest.
- No claim in the title or thumbnail that the video doesn't pay off.
- `thumb_line` in meta.json = the number (from 0) of the script line whose scene best shows the TOPIC (the food, the
  person, the object), not a door, a question mark or a plain background.

## 4. The rest of the script

- Lines 1-2 confirm the title, open one question and show the subject. No greeting, no channel intro.
- One idea per line, with something new on screen each time.
- Say the answer plainly when it comes. One ask at the end, not three.
- The first two lines of `intro` are what search shows, so use the words a person would type for this question.
