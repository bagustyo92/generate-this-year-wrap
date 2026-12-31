# Story format

One file per wrap, made of four kinds of blocks and nothing else. The builder adds the engine (tap, hold, keys, progress bar, last-page grid, and the share button in the personal wrap), the motion classes, the fonts you name, and everything the `{{kit:…}}` tags draw. Do not build any of those yourself.

```html
<style>
  :root { --yw-room: #2f6f73; --yw-room-font: "Gloock"; }
  .story { --yw-ink: #fff; font-family: Figtree, sans-serif; }
  .s1 { background: #8fc7bd; }
</style>
<svg class="shared" aria-hidden="true">
  <symbol id="seed" overflow="visible">…</symbol>
  <defs><linearGradient id="dusk">…</linearGradient></defs>
</svg>
<section class="story s1" data-title="Short name" data-duration="8000">
  <svg class="scene" viewBox="0 0 360 640" aria-hidden="true">… the whole picture …</svg>
  <h2>…</h2>
  <p><b data-count>{{human.prompts}}</b> prompts</p>
</section>
<section class="gallery" data-title="Heading of the last page">
  <svg class="scene" viewBox="0 0 360 640" aria-hidden="true">… backdrop …</svg>
</section>
```

- `<svg class="shared">` (one): symbols, patterns, gradients and filters used by more than one story. An id defined inside a story works only in that story.
- `<svg class="scene">` fills the canvas. HTML text goes on top of it when it comes later in the source.
- Ids must be unique in the whole file.

## Canvas

- Every story is a fixed 360x640 px canvas. The engine scales it, and the PNG is the same canvas at 3x. Use px. No `vw`/`vh`, no `position: fixed`.
- Keep text out of the top 28 px (progress bar) and the bottom 64 px (share button). The picture fills the whole canvas, edge to edge.
- Smallest text 13 px. Contrast at least 4.5:1, 3:1 for large text. Text over a busy picture needs a calm area of its own.
- Style `.story` and your own classes, never `html` or `body`. `.story` text is `position: static` unless you place it.

## What is allowed

- HTML, CSS, inline SVG. Extra images and fonts only as `data:` URIs that the user owns or that are free to use.
- No `<script>`, no `on…` handlers, no links, no external files. Interaction goes through `data-poke`, see `creative-kit.md`.

## Motion

The base style must be the **final** state. Animate *from* something. The PNG, the grid and reduced-motion users all see the page with animations off, so anything that starts at `opacity: 0` and depends on an animation to appear will be missing there. The engine pauses animations on hold and replays them on each visit.

## Numbers

`{{path}}` or `{{path|format}}`, also inside attributes such as `style="height:{{months.0.share_of_top|raw}}%"`.

| Format | Result |
|---|---|
| none | grouped number (1,284 or 1.284), or the text itself |
| `raw` | value as stored, for CSS and SVG |
| `pct` | rounded with a percent sign |
| `month`, `weekday` | name from a month number (1 = January) or weekday number (0 = Monday) |
| `hour` | 23:00, in Indonesian 23.00; also for clock times such as `top.latest_prompt.time\|hour` |
| `date` | 4 May |

Common paths (open `stats.json` for all of them; list positions start at 0, so `months.0` is January):

- `human.prompts`, `human.chats`, `human.active_days`, `human.longest_streak.days`, `human.prompts_per_chat`, `human.first_day|date`
- `top.month.month|month`, `top.day.date|date`, `top.day.prompts`, `top.hour.hour|hour`, `top.longest_chat.prompts`, `top.latest_prompt.time|hour`
- `months.N.prompts`, `months.N.share_of_top`, `hours.N.share_of_top`, `weekdays.N.share|pct`, `weekend.share|pct`, `parts_of_day.night.share|pct` (night 0 to 5, morning 5 to 12, afternoon 12 to 18, evening 18 to 24)
- `habits.thanks`, `habits.please`, `habits.why`, `habits.fix`, `habits.again`, `habits.sorry`, `habits.questions`, `habits.one_word_yes`, `habits.median_words`: prompts that contain such a word in English or Indonesian, so call them that
- `commits.total`, `commits.active_days`, `commits.months.N.commits`, `commits.top_day.commits`
- `agents.sessions`, `agents.subagent_runs`, `unclear.sessions`
- `sources.N.name`, `sources.N.share|pct`, `projects.N.share|pct` (`projects.N.name` exists only in the personal file)

Kit tags take a list as `months.prompts`, `hours.prompts`, `weekdays.prompts` or `commits.months.commits`.

The builder refuses digits you typed, except the wrap's year. For something that is not a statistic, such as a shirt number, put it in an element with `data-literal`. Do not use `data-literal` to get a statistic past the check.

A value can be missing (`null`, or no `habits` when there is no text). Leave that story out.

## The builder also refuses

What does not fit the mood: the list is at the end of `mood-elegant.md` and `mood-playful.md`. `--plain` skips those rules, only when the user asked for a plain wrap.

## Theming the engine

- On `.story` or one story: `--yw-ink` (progress bar colour there).
- On `:root`: `--yw-room` (background of the last page), `--yw-room-ink`, `--yw-room-font`, `--yw-room-size` (heading of the last page), `--yw-tilt` (such as `3deg`, tilts the thumbnails, playful only), `--yw-edge` and `--yw-edge-ink` (border around thumbnails, such as `4px` `#fff`), `--yw-share-bg`, `--yw-share-ink`, `--yw-radius` (share button; in the elegant mood it is an outline in the story's `--yw-ink` unless you set these), `--yw-room-weight`, `--yw-thumb` (corner radius of the thumbnails, elegant only).

Languages other than English and Indonesian: pass `--labels labels.json` with your translations of `share`, `working`, `saved`, `failed`, `all`, `open`, `story`, `memory`, `player`. Month and weekday names are then best avoided, or written by hand.
