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
    display = [f for f in kit.FONTS if not kit.FONTS[f][2].startswith("text face")]
    pick = {"World": rnd.sample(WORLDS, 5), "Energy": rnd.sample(ENERGIES, 3), "Material": rnd.sample(MATERIALS, 3),
            "Camera": rnd.sample(CAMERAS, 2), "Hero": rnd.sample(HEROES, 3), "Palette": rnd.sample(PALETTES, 3), "Lettering": rnd.sample(display, 4)}
    print("Cards for the %s wrap. Bend them until they fit this user; a card is a push, not an order.\n" % args.kind)
    for name, cards in pick.items():
        print("%-10s %s" % (name, ("\n" + " " * 11).join(c + (" (%s)" % kit.FONTS[c][2] if name == "Lettering" else "") for c in cards)))
    used = before(os.path.dirname(args.base))
    if used:
        print("\nAlready done in earlier wraps, stay far away from these:")
        for line in used:
            print("  - " + line)
    return 0
