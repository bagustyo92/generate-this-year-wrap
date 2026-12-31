"""Deal random creative cards, so two runs do not start from the same first idea."""
import glob
import os
import random
import re

WORLDS = """a night market where every stall sells one habit|a wrestling show with a very small champion|a submarine crew exploring a bathtub
a bakery run by nervous bread|a space post office with late parcels|a karaoke bar for household appliances|a dinosaur school trip
a mountain that is also somebody's grandmother|a cooking show going slightly wrong|an ant colony with a stadium|a laundromat at 2 am where the clothes talk
a monster truck rally for snails|a jungle radio station|a pirate ship staffed by office supplies|a haunted house where the ghosts are helpful
a city built inside a fridge|a talent show for vegetables|a cloud factory on a busy day|a fishing village on the moon|a parade with one float per month
a detective office run by a cat|an underwater disco|a train where each carriage is a different season|a theme park designed by a five-year-old
a robot learning to dance|a museum guarded by paintings|a street of tiny shops seen from a pigeon's back|a football match against the weather
a volcano that makes snacks|a mailman crossing every biome|a band on tour in a van that is too small|a treehouse that keeps growing
an aquarium shop with ideas instead of fish|a circus where the audience performs|a garage inventor's launch day|a beach where the sandcastles have mayors
a kaiju who only wants to help|a library with a slide|a bus full of commuters from mythology|a hospital for broken toys|a snack drawer society with its own elections""".replace("\n", "|").split("|")
ENERGIES = """slapstick, things fall over|parade, everybody marching|cosy and silly|sports commentary, breathless|cartoon chaos, controlled
dreamy and floating|boss fight|Sunday morning cartoon|carnival, loud and hot|proud school play|heist, whispering|summer holiday""".replace("\n", "|").split("|")
MATERIALS = """cut paper with hard little shadows (material paper)|modelling clay, puffy and shiny (material clay)|die-cut stickers on a loud pattern (material sticker)
fat black cartoon outlines, 1930s rubber hose|crayon on coloured card (material crayon)|misregistered two-ink print (material offset)|pixel sprites, big pixels
flat shapes with no outlines and clashing colours|felt and stitches, dashed outlines|glowing signs on a coloured night, never black (material neon)
wobbly marker drawing (material wobble)|chunky wooden toys|screen-printed fruit-crate label|balloons and inflatables (material clay, high shine)""".replace("\n", "|").split("|")
CAMERAS = """one long world the camera travels through: each story starts where the last one ended|a zoom: from tiny to huge, story by story|one building cut open, one room per story
the same spot through one day, light and weather change|a chase from left to right|falling downwards through layers|a stage where the set changes|a map visited stop by stop
looking straight down from above|a side-scrolling game level""".replace("\n", "|").split("|")
PALETTES = """#ff3d7f #ffc800 #00b8a9 #3d2cff #fff3d6|#ff6b00 #ffd23f #0ead69 #540d6e #ee4266|#00c2ff #ff2e93 #fff200 #1b0f4b #7cff6b
#e63946 #f1faee #06d6a0 #ffb703 #3a0ca3|#ff90e8 #ffc900 #23a094 #90a8ed #161032|#f72585 #7209b7 #4cc9f0 #f9f871 #ff9f1c|#d62828 #f77f00 #fcbf49 #2a9d8f #1d3557
#ff5964 #35a7ff #ffe74c #6bf178 #38184c|#b5179e #ffd60a #80ed99 #ff5400 #22577a|#ff7ab6 #ff3b1f #ffd400 #0077ff #00a86b""".replace("\n", "|").split("|")
HEROES = """an object from their year that grew legs|the food they would order at that hour|an animal with one human problem|a tool with strong opinions
a weather event in shoes|a tiny official who takes the job too seriously|a snack that is afraid of being eaten|a vehicle with feelings|a plant with ambitions|a very old thing doing something new""".replace("\n", "|").split("|")


# --- the elegant mood: quiet subjects, one drawing technique, few tones ---------------------------
MOODS = ("elegant", "playful")
SUBJECTS = """one lake seen at twelve moments|a single long thread that is knotted, woven and finally cut|bird migration over a map without names|a glasshouse, one plant per story
the moon and what it does to water|a paper kite and the line that holds it|a string instrument taken apart, piece by piece|a moth collection, wings drawn from the data|a lighthouse and how far its beam reaches
a coastline changing with the tide|seeds, from dormant to scattered|a spinning top losing and finding its balance|glass vessels filled to different heights|a flock of starlings folding in the air|a bicycle wheel, spokes and shadow
a garden path of stepping stones|a night train seen only through its windows|dyed cloth hanging to dry|a sundial through one day|the inside of a shell|ink dropped in water|a bridge under construction, span by span
a mobile that stays in balance|swimming lanes from above|contour lines of an island nobody has visited|a tree through one year, seen from the same bench|pebbles sorted by an unknown rule|a comet and its long return
ceramic bowls and their cracks mended in gold|rain on a window, drop by drop|an orchard planted in rows|salt crystals growing|a fan opening one rib at a time|feathers, one per month|a pool table after the break|swallows on wires""".replace("\n", "|").split("|")
DRAWINGS = """hairlines of one weight, no fills at all|flat shapes that overlap and mix where they cross (mix-blend-mode multiply)|engraving: parallel lines that swell and thin to make volume|one continuous line that never leaves the paper
soft gradients inside sharp silhouettes|botanical plate: fine outline, pale wash slightly off the line|stipple: precise dots, denser in the shade|cut paper with one soft shadow|risograph in two inks, perfectly registered
contour lines, like a survey map|translucent layers, like tracing paper|solid silhouettes against a large sky|isometric, thin edges and three tones per object|lines radiating from one exact centre""".replace("\n", "|").split("|")
COMPOSITIONS = """the drawing runs off one edge, the text sits in the opposite corner|a horizon at one fifth, everything above it is air|very small in the exact middle, one line of text far below|a vertical thing at one third, text set beside it, low
a number so large it becomes the landscape|a diagonal that leads the eye to the only number|the drawing fills the lower half, one short line above|text at the very bottom, drawing hanging from the top|seen straight from above, centred, the number inside
an extreme close-up of a detail|two things far apart and the space between them is the point|a thin column down the page, one label per step""".replace("\n", "|").split("|")
TONES = """ultramarine, sky and pale lilac, accent persimmon|bottle green, moss and mint, accent coral|plum, mauve and shell pink, accent chartreuse|petrol, teal and ice blue, accent marigold|saffron, apricot and butter, accent deep blue
oxblood, rose and blush, accent turquoise|indigo, periwinkle and pale peach, accent vermilion|olive, pistachio and pale yellow, accent violet|cobalt, cornflower and warm pink, accent lemon|brick, salmon and sky blue, accent ink green
aubergine, lavender and soft lime, accent tangerine|jade, celadon and pale rose, accent crimson|mustard, sand yellow and powder blue, accent aubergine|deep sea blue at the start warming to coral at the end, one tone per story|forest green in the morning, violet by the last story""".replace("\n", "|").split("|")
QUIET = """one light goes on in the distance|a bird leaves and the wire swings back|the line redraws itself as something else|the water becomes still|one drop falls and the rings spread|the shadow turns to another hour|a closed thing opens, once
the smallest thing in the picture turns out to be the user|the accent colour moves to another month|a second, dry sentence appears under the first|a petal lets go|the night shows its stars""".replace("\n", "|").split("|")
SETTINGS = """Gloock + Figtree|Young Serif + Familjen Grotesk|Bodoni Moda + Jost|Brygada 1918 alone, two weights|Syne + Figtree|Bricolage Grotesque alone, light and bold|Familjen Grotesk alone|Jost alone, light and very large|Gloock + Jost
Bodoni Moda + Familjen Grotesk|Young Serif alone|Brygada 1918 + Jost|Syne + Jost|Bricolage Grotesque + Brygada 1918""".replace("\n", "|").split("|")
WITS = """a naturalist noting an unusual specimen|a museum label that knows more than it says|a weather report|a caption under an old photograph|a friend who raises one eyebrow
a very short letter|stage directions|instructions for something simple|an astronomer's logbook|a proverb that is slightly wrong""".replace("\n", "|").split("|")


def before(root):
    """First lines of earlier concept notes, so this run can avoid them."""
    out = []
    for path in sorted(glob.glob(os.path.join(root, "*", "concept-*.md"))):
        try:
            with open(path, encoding="utf-8") as fh:
                line = re.sub(r"^[#\s]*(?:concept:)?\s*", "", fh.readline(), flags=re.I).strip()
        except OSError:
            continue
        if line:
            out.append("%s: %s" % (os.path.basename(os.path.dirname(path)), line[:120]))
    return out


def cmd_spark(args):
    rnd = random.Random(args.seed) if args.seed else random.SystemRandom()
    from . import kit
    if args.mood == "elegant":
        pick = {"Subject": rnd.sample(SUBJECTS, 6), "Drawing": rnd.sample(DRAWINGS, 4), "Page": rnd.sample(COMPOSITIONS, 6), "Tones": rnd.sample(TONES, 3),
                "Voice": rnd.sample(WITS, 3), "Surprise": rnd.sample(QUIET, 3), "Type": rnd.sample(SETTINGS, 3)}
    else:
        display = [f for f in kit.FONTS if f not in kit.ELEGANT and not kit.FONTS[f][2].startswith("text face")]
        pick = {"World": rnd.sample(WORLDS, 5), "Energy": rnd.sample(ENERGIES, 3), "Material": rnd.sample(MATERIALS, 3), "Camera": rnd.sample(CAMERAS, 2),
                "Hero": rnd.sample(HEROES, 3), "Palette": rnd.sample(PALETTES, 3), "Lettering": rnd.sample(display, 4)}
    print("%s cards for the %s wrap. Bend them until they fit this user; a card is a push, not an order.\n" % (args.mood.capitalize(), args.kind))
    for name, cards in pick.items():
        print("%-10s %s" % (name, ("\n" + " " * 11).join(c + (" (%s)" % kit.FONTS[c][2] if name == "Lettering" else "") for c in cards)))
    used = before(os.path.dirname(args.base))
    if used:
        print("\nAlready done in earlier wraps, stay far away from these:")
        for line in used:
            print("  - " + line)
    return 0
