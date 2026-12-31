# Creative kit

Ingredients, not a template. Run `yearwrap.py kit` once (with the same `--out` as your other commands) and open the pictures it names: you will choose better after seeing them. Nothing here replaces drawing: the body of your character, the place and the props are yours.

A tag in your story source, `{{kit:NAME key=value key="two words"}}`, becomes inline SVG when you build. Values cannot contain other `{{…}}`. Positions are in canvas pixels (360x640). `seed=` gives another version of anything random.

Common keys: `x` `y` position, `s` scale, `rot` degrees, `flip=1`, `fill` `stroke` `width`, `filter=ID` of a material, `class` for motion.

**Elegant mood:** use `each`, `ring`, `ride`, `at`, `field`, `contour`, `strata`, `shape`, `ground`, `curve`, the materials `paper` and `grain`, the quiet motion set and the elegant fonts. Everything marked *playful* is refused there.

## Characters (playful)

Draw a body with `<path>`: an object, animal or food with an unmistakable outline. Then add kit parts. Order: back limbs, body, pattern or belly, face, front limbs, props.

- `{{kit:face mood=joy style=round x=180 y=300 s=1.2 look=.6 looky=-.3}}` about 70 px wide at `s=1`. `mood`: joy laugh wow smug sleepy panic love dizzy grumpy sing cry focus wink shy. `style`: dot round tall kawaii pixel. `x` `y` is the point between the eyes, the mouth sits about 18 px lower, brows reach 25 px higher (times `s`). `look` moves the pupils from -1 to 1: let the character look at the data. Also `ink white blush tongue gap mouth`.
- `{{kit:limb from="150,330" to="90,280" bend=25 end=glove fill=#fff ink=#1b1430 width=9}}` rubber-hose arm or leg. `end`: glove mitt point thumb shoe boot none. `from` is the shoulder or hip, `to` the wrist or ankle in the coordinates of the group around it; the hand adds about 25 px. `bend` is how far the elbow sticks out, negative for the other side, `toe=left` turns a shoe.

Draw arms that reach up or across *before* the head, otherwise they cut through the face. A pose is mostly limbs and tilt. Falling, pushing, hiding, stretching and carrying are different pictures; standing and waving on every page is one picture.

## Shapes and places

- `{{kit:shape type=blob w=120 h=90 fill=#ff3d7f stroke=#1b1430 width=4 rough=3}}`: blob burst scallop star heart cloud splat flower drop bolt sparkle crown bubble ribbon leaf egg wonky squiggle arrow circle gem flame puddle moon. `x` `y` is the middle, `w` `h` the full size. `n` sets the number of points, `rough` makes it hand-cut.
- `{{kit:ground type=hills y=470 amp=24 n=5 fill=#00b8a9}}` full-width land, filled to the bottom: hills waves drips grass city torn (`drips` hangs from the top). Stack two or three in different tones for depth.
- *Playful:* `{{kit:rays x=180 y=300 r=520 n=18 fill=#ffc800 class=k-spin}}` sunburst.
- *Playful:* `{{kit:pattern id=floor type=checker a=#fff b=#ff3d7f size=28 rot=15}}` inside `<defs>`, then `fill="url(#floor)"`: checker dots halftone stripes waves gingham terrazzo scales zigzag plus flowers stars grid bricks confetti hearts leopard tiles. Colours `a` (background) `b` `c` `d`.
- `{{kit:material id=mat type=sticker}}` inside `<defs>`, then `filter="url(#mat)"` on a group: sticker clay wobble crayon grain paper neon offset. `size` and `color` tune it. Put `clay`, `crayon` and `grain` on the body and draw the face after it, outside the filter, so the eyes stay clean. Filters cost speed: at most about six filtered groups per story, and never one per copy in a crowd.

## Things that carry data

First draw one thing as `<symbol id="fish" overflow="visible">` with its feet at 0,0, then let the numbers multiply or stretch it. These read `stats.json` themselves, so the picture is as true as the text.

- `{{kit:each data=months.prompts use="#fish" x=20 y=480 w=320 by=scale min=.2 max=1 label=month class=k-grow}}` one per value. `by`: `scale`, `stretch` (height follows the value; `max` also sets the width, so draw the symbol at its full final height and keep `max=1`), `lift` (same size, raised by `h`), `stack` (one per `per`, `step` px apart, for things that read as separate pieces). `use` can hold several ids; they alternate per value, in a stack per piece. The largest gets the class `k-top`. `label`: month weekday hour value. `from=8 to=18` shows only part of the list (positions from 0; the largest of the whole year stays the measure).
- `{{kit:ring data=hours.prompts use="#petal" x=180 y=300 r=60}}` around a circle, midnight at the top. Draw the symbol growing upwards, about 100 tall. A zero still draws at `min` (default .2): set `min=0` when nothing should be there, here and in `each`.
- `{{kit:field n=commits.total per=1 use="#seed" last="#spark" x=180 y=300 w=280}}` that many copies in strict order. `shape`: `spiral` (sunflower head), `grid` (`cols`, `row` = row height), `ring` and `arc` (`rows`, `inner` radius, `sweep` degrees). `aim=1` turns every copy outwards, `min` `max` grow it from first to last, `last` draws the final one as something else. Symbols of 2 to 8 px work best. With `per=10` tell the viewer what one stands for.
- `{{kit:contour data=months.prompts x=180 y=300 r=60 h=90 n=12 stroke=#123f44 width=1.1 class=k-trace}}` nested closed lines, round inside and shaped by the values at the rim: island, tree rings, petals, a shell. First value at the top, clockwise.
- `{{kit:strata data=months.prompts x=0 y=420 w=360 h=130 n=18 step=11 stroke=#123f44 width=1.1}}` parallel lines under the shape of the values, calming down with depth: sea, hills, cloth. `calm` sets how fast, `fill` lets nearer lines cover the ones behind.
- *Playful:* `{{kit:pile n=commits.total use="#bun #cake" x=180 y=560 w=280 cell=24 class=k-drop}}` a heap, `shape=box` fills a crate. Cell size that fills an area: the square root of width x height / copies.
- *Playful:* `{{kit:scatter n=human.active_days use="#fish" box="20 120 320 360" min=.7 max=1.2 class=k-swim}}` a crowd. Large numbers need `per=10`; then tell the viewer what one stands for (`<span data-literal>1 bun = 10 commits</span>`). A plain `n=30` is decoration: never let it look like a count.
- `{{kit:ride data=months.prompts x=0 y=470 w=360 h=220 stroke=#fff width=10}}` the values as a smooth line: coaster, hill, wave, tongue. `close=1 fill=…` fills it. Put the character on it: `<g transform="{{kit:at data=months.prompts x=0 y=470 w=360 h=220 i=top dy=-30 lean=1}}">…</g>` with the same numbers; If the busiest month is December, the end of a full-width ride is the edge of the canvas: use `w=300`. `i` is top, low, last or a position from 0. To stand on an `each` instead, add `on=each` and give `at` the `x`, `y` and `w` of that `each`, with `h` = its tallest height (symbol height x `max`, or its `h`).

## Lettering

Name a kit font in your CSS or `font=` and it is embedded; unused ones cost nothing.

**Elegant** (two families at most): Gloock, Young Serif, Bodoni Moda (hairlines: only from 40 px), Brygada 1918, Syne, Bricolage Grotesque, Familjen Grotesk, Jost, Figtree. Weights are variable where `yearwrap.py kit` shows a range: Jost at 300 and 90 px is a drawing in itself.

**Playful** (one loud display font plus Fredoka or Nunito for small text): Bagel Fat One, Cherry Bomb One, DynaPuff, Sour Gummy, Grandstander, Darumadrop One, Caveat Brush, Shrikhand, Bungee, Gasoek One, Dela Gothic One, Rampart One, Climate Crisis, Boldonse, Modak, Rubik Bubbles, Kablammo, Pixelify Sans.

- *Playful:* `<h2>{{kit:letters text="Halo lagi" tilt=8 colors="#fff #ffc800" class=k-jelly}}</h2>` HTML, every letter moves on its own. `value=human.prompts` prints a number from the script.
- `{{kit:curve id=c1 text="grand opening" x=180 y=120 w=280 bend=40 font="Shrikhand" size=34 fill=#fff}}` SVG text on an arc.

## Motion

Put a class on a `<g>` that has **no** `transform` attribute, inside the group that does the placing.

- *Quiet, both moods.* Enter once: `k-fade k-settle k-unveil k-trace k-raise` (`k-trace` draws a line; kit lines are ready for it, your own `<path>` needs `pathLength="1"`). Alive: `k-drift k-tide k-lean k-orbit k-glow`, 6 to 160 seconds long. `--t` duration, `--d` delay, `--a` amount, `--i` staggers copies.
- *Playful.* Enter once: `k-pop k-drop k-rise k-grow k-left k-right k-peek k-zoom k-draw`. Delay with `style="--d:.4s"`.
- *Playful.* Alive forever: `k-bob k-float k-sway k-breathe k-jelly k-wiggle k-stomp k-wave k-spin k-swim k-pulse k-blink k-drip k-tada`. `--t` is the duration, `--a` the amount. For `k-wave` set the shoulder with `--ox` and `--oy`.
- Combine by nesting: `<g transform="translate(180 300)"><g class="k-drop"><g class="k-breathe">…</g></g></g>`.
- A big number: `<b data-count>{{human.prompts}}</b>` counts up when the story opens.
- Your own `@keyframes` are welcome when they start *from* something and end at the drawn state.

## Surprises

`data-poke="what happens"` makes any element tappable. Each tap steps `data-poked` to 1, then back (`data-steps="3"` for more), on the element and on its story, and CSS does the rest:

```css
.lid { transition: transform .4s; transform-box: fill-box; transform-origin: 0 100%; }
.story[data-poked] .lid { transform: rotate(-70deg); }
.secret { opacity: 0; } .story[data-poked] .secret { opacity: 1; }
```

*Playful:* `data-burst="#star"` throws sixteen copies of a shared symbol. Add `k-hint` to an inner group so it invites a tap. A poke should pay off: playful, a second joke or something escaping; elegant, one slow change (use `transition: … 1.2s`). The unpoked picture is what the PNG shows, so it has to be complete, and nobody may need the poke to understand the story. Text that only appears on a poke counts for the rules like any other text.
