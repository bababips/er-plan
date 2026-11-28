# The clip per item — search spec

A card on the build site says where a thing is in words. Vlad wants the words backed by a picture of the
spot and a video that shows how to get there: «надо объяснить где именно он сидит, желательно со
скриншотом его местоположения, + прикрепить ссылку на видео с ютуба». The searching is the job; the
build code is not yours to touch.

## Input

`D:\Tools\er-plan\videos\items.json` — every item: `id`, `name`, `kind`, `where_en`, `where_ru`.
You get a batch of ids in the task. Only those.

## Output

One file per batch: `D:\Tools\er-plan\videos\part-<n>.json` — a JSON array, one object per item,
same order as the batch:

```json
{
  "id": "c140722",
  "name": "Academy Glintstone Staff",
  "video": {
    "url": "https://www.youtube.com/watch?v=XXXXXXXXXXX",
    "t": 754,
    "frame_t": 750,
    "title": "exact video title",
    "channel": "channel name",
    "duration": 1832
  },
  "evidence": "what in the transcript/description proves the item is shown at t",
  "where_one_line": "one sentence, Russian, where the thing physically sits",
  "note": ""
}
```

`video: null` and a `note` when nothing trustworthy was found. An honest gap beats a wrong link.

## What a usable video is

- A guide where the viewer sees the item being picked up, or its container/body/chest opened.
- `t` = the second the item is picked up or the container is opened. `frame_t` = a second where the
  spot itself is clearly on screen (usually 2–6 seconds before `t`): a frame will be cut there and
  must show the place, not a menu or a loading screen.
- Chapters or a description with timestamps are the best source for `t`; the transcript is the
  proof. `t` must not be the video start unless the item is shown right at the start.
- One video per item is enough. No compilations that race past the spot in two seconds.
- Prefer a video where the same place name as `where_en` is visible or spoken.

## How to check (yt-dlp is at `D:\Tools\yt-dlp.exe`)

Duration, title, uploader:

```
& "D:\Tools\yt-dlp.exe" --no-warnings --skip-download --print "%(duration)s|%(title)s|%(uploader)s" <url>
```

Transcript (subtitles only, never the video itself):

```
& "D:\Tools\yt-dlp.exe" --no-warnings --skip-download --write-auto-subs --sub-langs "en.*,ru.*" --sub-format vtt -o "D:\Caches\Temp\yt\%(id)s.%(ext)s" <url>
```

Then read the `.vtt` with the read tool and find the line with the item or its giver; the timestamp
next to it is your `t`. Chapters come from `--print "%(chapters)j"`.

## Rules

1. No invented links and no invented timestamps. Every field is checked by the harness afterwards:
   the link must answer, the timestamp must be inside the video.
2. English names for titles and channels; `where_one_line` in Russian, one sentence, no fluff.
3. Do not download video files, do not write anywhere except `D:\Tools\er-plan\videos\`.
4. Do not touch `build.py`, the site or the vault.
5. Return a one-line report: how many items done, how many with a video, how many gaps.

— Рейна, 28.11.2026
