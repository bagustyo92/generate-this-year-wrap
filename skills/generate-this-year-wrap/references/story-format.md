# Story format

You write one file per wrap: `<style>` blocks and `<section class="story">` blocks, nothing else. The builder adds the engine (tap, hold, keys, progress bar, last-page grid, and the share button in the personal wrap). Do not build any of those yourself.

```html
<style>
  .story { --yw-ink: #fff; background: #0b3d2e; color: #fff; }
  .tide { position: absolute; left: 24px; bottom: 90px; }
</style>
<section class="story" data-title="Short name for the grid" data-duration="7000">
  <h2>…</h2>
  <p>{{human.prompts}} prompts</p>
</section>
```

## Canvas

- Every story is a fixed 360x640 px canvas. The engine scales it, and the PNG is the same canvas at 3x. Use px. No `vw`/`vh`, no `position: fixed`.
- Keep text out of the top 28 px (progress bar) and the bottom 64 px (share button). Art may fill the whole canvas.
- Font widths differ per computer. Leave spare room next to big lettering, and use `<br>` only where the lines clearly fit.
- Smallest text 13 px. The last page shows all stories at thumbnail size, so give each one a strong shape or colour.
- Text contrast at least 4.5:1, 3:1 for large text.
- Style `.story` and your own classes, never `html` or `body`.

## What is allowed

- HTML, CSS, inline SVG. Images and fonts only as `data:` URIs that the user owns or that are free to use.
- No `<script>`, no `on…` handlers, no links, no external files.
- Fonts: system stacks render everywhere, for example `Georgia, serif`, `"Avenir Next Condensed", "Arial Narrow", sans-serif`, `ui-monospace, Menlo, Consolas, monospace`, `Impact, Haettenschweiler, sans-serif`. For real character, draw the lettering as SVG paths.
- SVG ids must be unique in the whole file.

## Motion

The base style must be the **final** state. Animate *from* something: `@keyframes rise { from { transform: translateY(40px) } }`. The PNG, the grid and reduced-motion users all see the page with animations off, so anything that starts at `opacity: 0` and depends on an animation to appear will be missing there. The engine pauses animations on hold and replays them on each visit.

## Numbers

`{{path}}` or `{{path|format}}`, also inside attributes such as `style="height:{{months.0.share_of_top}}%"` (use `|raw` when CSS needs a plain number, for example `{{hours.23.share_of_top|raw}}`).

| Format | Result |
|---|---|
| none | grouped number (1,284 or 1.284), or the text itself |
| `raw` | value as stored |
| `pct` | rounded with a percent sign |
| `month`, `weekday` | name from a month number (1 = January) or weekday number (0 = Monday) |
| `hour` | 23:00 |
| `date` | 4 May |

Common paths (open `stats.json` for all of them; list positions start at 0, so `months.0` is January):

- `human.prompts`, `human.chats`, `human.active_days`, `human.longest_streak.days`, `human.prompts_per_chat`, `human.first_day|date`
- `top.month.month|month`, `top.day.date|date`, `top.day.prompts`, `top.hour.hour|hour`, `top.longest_chat.prompts`, `top.latest_prompt.time`
- `months.N.prompts`, `months.N.share_of_top`, `hours.N.share_of_top`, `weekdays.N.share|pct`, `weekend.share|pct`, `parts_of_day.night.share|pct`
- `habits.thanks`, `habits.please`, `habits.why`, `habits.fix`, `habits.one_word_yes`, `habits.median_words`: prompts that contain such a word in English or Indonesian, so call them that
- `commits.total`, `commits.active_days`, `commits.months.N.commits`, `commits.top_day.commits`
- `agents.sessions`, `agents.subagent_runs`, `unclear.sessions`
- `sources.N.name`, `sources.N.share|pct`, `projects.N.share|pct` (`projects.N.name` exists only in the personal file)

The builder refuses digits you typed, except the wrap's year. For something that is not a statistic, such as "24/7" or a route number in the artwork, put it in an element with `data-literal`. Do not use `data-literal` to get a statistic past the check.

A value can be missing (`null`, or no `habits` when there is no text). Leave that story out.

## Theming the engine

Set on `.story` or on one story: `--yw-ink` (progress bar colour on that story). Set on `:root`: `--yw-room` (page background and last page), `--yw-room-ink` (last page heading), `--yw-share-bg`, `--yw-share-ink`, `--yw-radius` (share button).

Languages other than English and Indonesian: pass `--labels labels.json` with your translations of `share`, `working`, `saved`, `failed`, `all`, `open`, `story`, `memory`, `player`. Month and weekday names are then best avoided, or written by hand.
