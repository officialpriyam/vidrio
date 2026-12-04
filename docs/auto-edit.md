# Auto Edit (beta)

Auto Edit adds optional music and visual effects before a clip is saved. The montage option combines finished
clips into a separate vertical video. The beta and all per-job capabilities default to off.

## Enable it

1. Set `AUTO_EDIT_BETA=true` for the API and the video worker (and every remote render worker), then restart them.
   With Docker Compose the setting in `.env` reaches both through `docker-compose.yml`.
2. Reload the create screen. The **Auto Edit** button with a **Beta** badge appears next to the clip settings.
   Enable the capabilities you want for that job.
3. Optionally fill the music folder (below).

With `AUTO_EDIT_BETA=false` (the default) the panel never renders, the backend never parses an `auto_edit`
field, and the render pipeline is byte-for-byte the existing one.

## Add music legally

Only use tracks you have the right to use: royalty-free music, tracks you licensed, or your own recordings.
Do not add copyrighted songs you do not have a license for; Vidrio does not bundle any music.

Put files in `AUTO_EDIT_MUSIC_DIR` (`backend/music` in Docker, mounted at `/app/music`), or upload them from the
Auto Edit panel (they land in `uploads/` inside that folder). Accepted: `.m4a`, `.mp3`, `.wav`, `.ogg`, `.flac`,
`.aac`. The file name becomes the track id (`Night Drive.mp3` → `night-drive`); a file named `auto.*` is reserved.
Every machine that renders video must mount the same folder, like `FX_LIBRARY_DIR`.

## How it works

After a clip is rendered, the worker plans and applies one FFmpeg pass:

- The plan is a declarative JSON document (`clip.autoedit.json` beside the clip): the track id, duration, gain,
  ducking settings, fades and loudness target. Planning is pure and unit-tested; the renderer only applies it.
- The track is looped to the clip length, trimmed with a short fade in/out, and set to a low base gain
  (`AUTO_EDIT_MUSIC_GAIN_DB`, default −20 dB).
- When the clip has speech, a `sidechaincompress` stage ducks the bed under the voice (threshold −26 dB,
  `AUTO_EDIT_DUCK_RATIO` default 8, 80 ms attack, 350 ms release) before the two are mixed with `amix`
  (`normalize=0`, so the voice keeps its level).
- The mix is loudness-normalized to −14 LUFS, −1.5 dBTP, LRA 11.
- The video stream is copied (no re-encode). The new file replaces the old one atomically, so a failed pass
  leaves the original clip untouched.
- Any failure (missing track, unreadable file, FFmpeg error, timeout) is logged per stage and the original clip is
  kept; the task still succeeds.
- The processing activity drawer shows Auto Edit and clip counters during the pass. The worker logs stage timings
  (`scan_ms`, `plan_ms`, `render_ms`).
- S3-compatible storage keeps the JSON plan next to the clip. A storage failure on the optional plan is logged
  separately so it does not prevent the finished video from being saved.

The request is stored on the task (`tasks.auto_edit`, JSONB), so retries and resumes keep the choice. Two
requests for the same video are only deduplicated when their Auto Edit settings match.

Visual effects offer low, medium, and high intensity. The plan records fades, a light grade at higher
intensities, and a punch-in around estimated transcript emphasis. **Only when needed** uses pauses to
place fades and allow music. It uses transcript emphasis and audio level to decide whether to punch in.

The montage takes the first two to four generated clips in order. Pick the count before submitting.
Each clip contributes up to 45 seconds, with a 120-second total and a 500 MiB input limit. The renderer
normalizes each clip to 9:16, fades at joins, and carries through the clips' mixed audio. A montage failure
keeps the individual clips. The preview job still produces a single clip.

## Limits and settings

| Variable | Default | Purpose |
|---|---|---|
| `AUTO_EDIT_BETA` | `false` | Master switch. Off: no UI, no parsing, no extra render path |
| `AUTO_EDIT_MUSIC_DIR` | `backend/music` (`/app/music` in the image) | The licensed music folder; uploads go to its `uploads/` subfolder |
| `AUTO_EDIT_MAX_CLIP_SECONDS` | `180` | Longer clips skip music instead of holding the worker |
| `AUTO_EDIT_MAX_TRACK_MB` | `20` | Largest accepted track (library scan and uploads) |
| `AUTO_EDIT_MUSIC_GAIN_DB` | `-20` | Base bed level under the clip audio |
| `AUTO_EDIT_DUCK_RATIO` | `8` | How hard speech pushes the bed down |
| `AUTO_EDIT_RENDER_TIMEOUT_SECONDS` | `300` | Wall-clock limit for one mix |

## Try it

1. Drop a licensed track into `backend/music/` and restart the API (the panel lists tracks on load).
2. Create a clip with **Auto Edit → Background music** on. Leave the track on "Match the video", or pick one.
3. While it renders, the task page shows the Auto Edit progress message. When the clip is done, it plays with the
   bed; `clip.autoedit.json` next to the rendered file records exactly what was applied.
4. To hear the difference with the same source, see the synthetic sample pair
   [before](images/auto-edit/before.mp4) / [after](images/auto-edit/after.mp4) (test pattern with a tone;
   demo data only).
5. Backend tests: `cd backend && .venv/bin/python -m pytest tests/unit/auto_edit tests/unit/test_auto_edit_api.py`.
   The renderer tests generate a two-second clip with FFmpeg and are skipped when FFmpeg is not installed.

## Known limitations

- Beta: results may vary; the panel says so.
- "Match the video" is a deterministic pick (task id + clip position), not mood or tempo analysis.
- Montage joins use fades. Beat-synced cuts and arbitrary clip selection are unavailable.
- Punch-in timestamps are estimated from the clip transcript. Check them in the edit plan after rendering.
- The bed restarts at the beginning of every clip; there is no continuous bed across a series.
- A silent clip gets music without ducking (there is no voice to key on).
- Tracks are shared by everyone on the instance; there is no per-user library yet.
- Clips longer than `AUTO_EDIT_MAX_CLIP_SECONDS` are skipped rather than mixed.
- Licensing is the operator's responsibility: keep only tracks you may use.
