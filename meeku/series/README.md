# The AI series (own animation)

`scenes.js` draws every frame of episode 1 from the time alone; `lib.js` has the camera, the painted figures and the robot. Nothing here runs by itself or publishes.

1. `timeline.py VOICE_DIR VOICE2_DIR meeku/series/ep1.yaml DATA_DIR` cuts the recorded voice (two recordings; the cut voice and the finished mix are in `sound/`) and times the subtitles
2. `mix.py VOICE_DIR DATA_DIR 59 a.m4a` mixes voice, music and effects at the channel's levels
3. `node render.js ROOTS part 0 1770 video.mp4` draws the film; `stills` and `thumb` draw single pictures. ROOTS is JSON: where `/`, `/img/`, `/end/`, `/brand/`, `/fonts/` and `/data/` are

`img/` has the presenter cut out of our earlier drawings. `bed`, `vault`, `desk`, `street` and `lens.jpg` are pictures 28-m3/08, 31-m3/06, 31/14, 30-m2/12 and 30-m2/07 of the `art-` releases.
`/end/` are the frames of `meeku/talking/end.mp4` at 1080x1920 (`%03d.jpg`, 30 a second).

Episode 2: `ep2.yaml`, `ep2.js` and `ep2.html` (`PAGE=ep2.html node render.js ...`, 1695 frames); `mix.py` takes `ep2.yaml` as its last argument. `family.jpg` is picture 31-m3/09.

Episodes 3 to 5: `epN.yaml`, `epN.js`, `epN.html`, what they share is in `common.js` (1722, 1680 and 1656 frames). Episode 4 has a second recording for line 10.

Every episode gets the channel's logo intro after its opening question (the owner's wish of 2026-12-31): `addintro.py EPISODE_DIR NEW_DIR SECOND` as the last step, with the cut that ends the question: 7.05, 5.1, 4.65, 4.5 and 4.55 for episodes 1 to 5.

Repairing a finished episode (first done for episode 3, 2027-01-02): `preview.yml` at commit 04c71b5 records ONE line and nothing else; `splice.py` puts it into the finished mix; then `timeline.py`, `render.js`, `package.py`, and `ci/check_output.py`. `/end/` are the first 162 frames of `meeku/talking/end.mp4` at 1080x1920. `metadata.txt`, `thumbnail.jpg` and `day.txt` stay, and `meta.json` gets the new line.
