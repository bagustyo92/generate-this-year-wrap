# Elegant mood

Simple, precise, unhurried. Think of a well-made picture book or a museum poster: one thing on the page, drawn with care, and room around it. It is not the playful mood with the colour turned down, and it is not a minimal template with a number in the middle. Build with `--mood elegant`, deal cards with `spark --mood elegant` (both are the default).

## Concept

Choose **one subject** that can carry the whole year and be looked at from several sides: a lake, a kite and its line, a glasshouse, a bicycle wheel. It must come from this person. The note holds:

- **Subject, and why this user.** What stays from story to story (a line, a light, a small bird) and what changes. This quiet motif replaces a mascot. It has no face.
- **One way of drawing**, kept throughout: hairlines, flat overlapping shapes, engraving, stipple, cut paper… Fix the line weights now (for example 0.8, 1.6 and nothing else).
- **Palette**: three to five related tones and **one** accent, as hex. The tones are real colours: no greys, no cream paper with a serif and terracotta, no dark page with one neon accent. The background may move through the tones, story by story, like light through a day; neighbours sit close, first and last may be far apart. The accent marks the one thing that matters on a page, and nothing else.
- **Type**: at most two families from the list in `creative-kit.md`, three sizes in the whole wrap: one large, one for reading (16 to 19 px), one small (13 px). A number drawn as the landscape of one page is a picture, not a fourth size.
- **The one surprise**: which story, what happens. There is exactly one in the wrap.

## Drawing

7 to 9 stories, at most 30 words each, one number, rarely two.

- **Draw one thing extremely well.** Real proportions, considered curves, an even line. Spend your effort here: a wing with its veins, a wheel with every spoke, a leaf that has weight. Three circles and a line is not an illustration. Look at the shape in your mind, write down its landmarks as coordinates, then draw it large; several hundred path points on a page is normal.
- **Let data shape it**: twelve ribs of the fan as long as the months, the coastline from the weeks, one seed per ten commits in a sunflower spiral. `field`, `contour`, `strata`, `ring`, `each` and `ride` do this exactly. A viewer should be able to see the busy month before reading about it.
- **At least half of the page stays empty**, and it is empty on purpose: the thing is placed against it, off-centre, cropped, hanging, or very small in a large field. If a page feels bare, make the drawing larger or finer. Never add a second object, a texture or a border to fill it.
- **Compose every page anew.** Text at the top left or bottom left on every page is one layout, not nine. Restraint turns into monotony quickly. Over the wrap use at least five of these: cropped by an edge, tiny in space, full-width horizon, hanging from the top, from directly above, vertical column, diagonal, extreme close-up, the number itself as the landscape. Change the scale hard between neighbours.
- **Text is part of the composition**: aligned to something in the drawing, left-aligned more often than centred, in one block, not scattered. No labels where a line of text already says it.
- **Movement is slow**: a line traces itself in three seconds, a wing leans by one degree, water shifts by a few pixels. One or two movements per page: `k-trace k-settle k-fade k-unveil k-raise` to enter, `k-drift k-tide k-lean k-glow k-orbit` to live. Give a page 8 to 10 seconds (`data-duration="9000"`).
- **The last page**: a calm backdrop from the same subject, straight thumbnails in rows. Set `--yw-room`, `--yw-room-ink` and `--yw-room-font`; keep the backdrop to one tone and a few lines so the thumbnails are the picture.

## Words

Dry and light, still casual, in the user's own language. Say less than you know. The joke is in the gap between the calm picture and what really happened. Short sentences. One exclamation mark in the whole wrap at most, better none.

- Good: "July: 44 commits. Nobody has asked July if it is okay."
- Not: "WOW, July was absolutely ON FIRE!!!"
- Not either: "A year of quiet reflection and growth." Elegant is not solemn, and poetic fog is not wit. Every line says something concrete about this user.

## Stays out

Sticker outlines, sunbursts, pattern-filled backgrounds, crowds of small objects, tilted cards, faces, speech bubbles, confetti, drop shadows on text, decorative frames, thin lines with no meaning, a small tag above the headline.

## The builder refuses

Fewer than 7 or more than 9 stories, more than 30 words in a story, hardly any drawing, nothing moving, loops faster than 4 seconds, bouncy motion classes, any number of pokes other than one, `data-burst`, loud kit tags and fonts, more than two families, `--yw-tilt`, more than four colour families, more than one exclamation mark, a missing gallery. Passing is the floor, not the goal.

## Ask yourself

- **Too much?** Name the one idea of the page. Take away each other element in turn: if nobody would miss it, it goes.
- **Too little?** Would a designer hang the picture on a wall? If the page is a number with an ornament beside it, draw again.
- **Same again?** Squint at the sheet. If two pages have the same silhouette, change the scale or the edge the drawing comes from.
- Is the accent used once per page, and does your eye go there first?
- Are the lines clean at full size: joints meet, curves have no kinks, spacing is even?
- Motion sheet, one second in: calm, and nothing jumps?
