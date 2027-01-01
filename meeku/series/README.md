# The AI series (own animation)

`scenes.js` draws every frame of episode 1 from the time alone; `lib.js` has the camera, the painted figures and the robot. Nothing here runs by itself or publishes.

1. `timeline.py VOICE_DIR meeku/stories/ai-series-01.yaml DATA_DIR` cuts the recorded voice (branch `preview-voice`) and times the subtitles
2. `mix.py VOICE_DIR DATA_DIR 39.6 a.m4a` mixes voice, music and effects at the channel's levels
3. `node render.js ROOTS part 0 1188 video.mp4` draws the film; `stills` and `thumb` draw single pictures. ROOTS is JSON: where `/`, `/img/`, `/end/`, `/brand/`, `/fonts/` and `/data/` are

`img/` has the presenter cut out of our earlier drawings. `bed`, `vault`, `desk` and `street.jpg` are pictures 28-m3/08, 31-m3/06, 31/14 and 30-m2/12 of the `art-` releases.
`/end/` are the frames of `meeku/talking/end.mp4` at 1080x1920 (`%03d.jpg`, 30 a second).
