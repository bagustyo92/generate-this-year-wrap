"""Creative kit: {{kit:NAME key=value}} in the story source becomes inline SVG or HTML.

Ingredients only. Faces, limbs, shapes, patterns, filters and data-driven crowds; the scenes are the model's.
Everything is seeded, so the same line always draws the same thing. Guide: references/creative-kit.md
"""
import base64
import html
import math
import os
import random
import re

TAG = re.compile(r"\{\{kit:([\w-]+)((?:\s+[\w-]+=(?:\"[^\"]*\"|[^\s\"}]+))*)\s*\}\}")
FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "kit", "fonts")
FONTS = {   # family: (file, CSS weight, character)
    "Bagel Fat One": ("bagelfatone", "400", "fat, soft, friendly"),
    "Cherry Bomb One": ("cherrybombone", "400", "bubbly, candy shop"),
    "DynaPuff": ("dynapuff", "700", "puffy, bouncy"),
    "Sour Gummy": ("sourgummy", "800", "gummy, squishy"),
    "Grandstander": ("grandstander", "800", "hand-lettered, school play"),
    "Darumadrop One": ("darumadropone", "400", "wobbly brush, folk toy"),
    "Caveat Brush": ("caveatbrush", "400", "marker handwriting"),
    "Shrikhand": ("shrikhand", "400", "swinging, truck art, retro"),
    "Bungee": ("bungee", "400", "arcade signs, city"),
    "Gasoek One": ("gasoekone", "400", "massive block, poster"),
    "Dela Gothic One": ("delagothicone", "400", "heavy, manga cover"),
    "Rampart One": ("rampartone", "400", "outlined blocks with depth, huge sizes only"),
    "Climate Crisis": ("climatecrisis", "400", "melting heavyweight"),
    "Boldonse": ("boldonse", "400", "tall blocks, loud"),
    "Modak": ("modak", "400", "inflated, almost no counters, huge sizes only"),
    "Rubik Bubbles": ("rubikbubbles", "400", "foam bubbles, huge sizes only"),
    "Kablammo": ("kablammo", "400", "comic explosion, huge sizes only"),
    "Pixelify Sans": ("pixelifysans", "700", "pixel game"),
    "Gloock": ("gloock", "400", "high contrast serif, dramatic numbers"),
    "Young Serif": ("youngserif", "400", "sturdy old-style serif, warm"),
    "Bodoni Moda": ("bodonimoda", "400 700", "fine hairlines, 40 px and up"),
    "Brygada 1918": ("brygada1918", "400 700", "bookish serif with sharp corners"),
    "Syne": ("syne", "400 800", "art-school sans, very wide when bold"),
    "Bricolage Grotesque": ("bricolagegrotesque", "300 700", "lively, ink traps"),
    "Familjen Grotesk": ("familjengrotesk", "400 700", "quirky, precise sans"),
    "Jost": ("jost", "300 600", "geometric sans, beautiful light numbers"),
    "Figtree": ("figtree", "400 700", "text face: neutral and friendly"),
    "Fredoka": ("fredoka", "400 700", "text face: round and warm"),
    "Nunito": ("nunito", "400 900", "text face: clear and soft"),
}


# What the elegant mood may use. The rest of the kit is loud on purpose.
ELEGANT = ("Gloock", "Young Serif", "Bodoni Moda", "Brygada 1918", "Syne", "Bricolage Grotesque", "Familjen Grotesk", "Jost", "Figtree")
LOUD_TAGS = ("face", "limb", "rays", "pattern", "scatter", "pile", "letters")
LOUD_MOTION = ("pop", "drop", "rise", "grow", "left", "right", "peek", "zoom", "stomp", "wave", "jelly", "wiggle", "spin", "swim", "pulse", "drip", "tada", "bob")


class KitError(ValueError):
    pass


def font_css(source):
    """@font-face rules for the kit fonts the story source names. Nothing else is embedded."""
    out, used = [], []
    for family, (name, weight, _note) in FONTS.items():
        if re.search(r"(?<!\w)%s(?!\w)" % re.escape(family), source):
            with open(os.path.join(FONT_DIR, name + ".woff2"), "rb") as fh:
                data = base64.b64encode(fh.read()).decode()
            out.append("@font-face{font-family:\"%s\";font-weight:%s;src:url(data:font/woff2;base64,%s) format(\"woff2\")}"
                       % (family, weight, data))
            used.append(family)
    return "\n".join(out), used


# --- small helpers -------------------------------------------------------------------------------

def _f(v):
    text = "%.1f" % v
    return text[:-2] if text.endswith(".0") else text


def _pt(p):
    return "%s %s" % (_f(p[0]), _f(p[1]))


def poly(points, close=True):
    return "M" + "L".join(_pt(p) for p in points) + ("Z" if close else "")


def smooth(points, close=True):
    """Soft curve through points (Catmull-Rom as cubic Beziers)."""
    n = len(points)
    get = (lambda i: points[i % n]) if close else (lambda i: points[max(0, min(n - 1, i))])
    out = "M" + _pt(points[0])
    for i in range(n if close else n - 1):
        p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out += "C%s %s %s" % (_pt(c1), _pt(c2), _pt(p2))
    return out + ("Z" if close else "")


def around(n, radius, start=-90):
    """n points around a circle; radius may be a function of the index."""
    out = []
    for i in range(n):
        a = math.radians(start + 360.0 * i / n)
        r = radius(i) if callable(radius) else radius
        out.append((math.cos(a) * r, math.sin(a) * r))
    return out


def rough(points, amount, rnd):
    return [(x + rnd.uniform(-amount, amount), y + rnd.uniform(-amount, amount)) for x, y in points]


class Args:
    """Typed access to key=value pairs. Unknown keys are errors, so typos do not pass silently."""

    def __init__(self, name, raw, stats, lang, show):
        self.name, self.stats, self.lang, self.show = name, stats, lang, show
        self.raw = {k: (q if q or v is None else v) for k, q, v in
                    ((m.group(1), m.group(2), m.group(3)) for m in re.finditer(r"([\w-]+)=(?:\"([^\"]*)\"|([^\s\"}]+))", raw))}
        self.raw = {k: "" if v is None else v for k, v in self.raw.items()}
        self.used = set()

    def text(self, key, default=""):
        self.used.add(key)
        return self.raw.get(key, default)

    def attr(self, key, default=""):
        return html.escape(self.text(key, default), quote=True)

    def num(self, key, default=0.0):
        value = self.text(key, None)
        if value is None:
            return default
        try:
            return float(value)
        except ValueError:
            raise KitError("kit:%s %s=%s is not a number" % (self.name, key, value))

    def nums(self, key, default):
        value = self.text(key, "")
        try:
            return [float(x) for x in re.split(r"[ ,]+", value.strip())] if value else list(default)
        except ValueError:
            raise KitError("kit:%s %s needs numbers" % (self.name, key))

    def pick(self, key, options, default):
        value = self.text(key, default)
        if value not in options:
            raise KitError("kit:%s %s=%s, choose from: %s" % (self.name, key, value, ", ".join(sorted(options))))
        return value

    def rnd(self):
        return random.Random("%s|%s" % (self.name, self.text("seed", "1")))

    def _walk(self, path):
        value = self.stats
        try:
            for part in path.split("."):
                value = value[int(part)] if isinstance(value, list) else value[part]
        except (KeyError, IndexError, ValueError, TypeError):
            raise KitError("kit:%s: no %s in stats.json" % (self.name, path))
        return value

    def number(self, key):
        """A whole number typed by hand (decoration) or a path into stats.json (data)."""
        value = self.text(key, "0")
        if re.fullmatch(r"\d+", value):
            return int(value)
        got = self._walk(value)
        if isinstance(got, bool) or not isinstance(got, (int, float)):
            raise KitError("kit:%s: %s is not a number in stats.json" % (self.name, value))
        return got

    def series(self, key="data"):
        """'months.prompts' -> the prompts of every month."""
        path = self.text(key)
        head, _, field = path.rpartition(".")
        rows = self._walk(head) if head else None
        if not isinstance(rows, list) or not rows or field not in rows[0]:
            raise KitError("kit:%s: %s=%s must be a list path such as months.prompts" % (self.name, key, path))
        return [r[field] for r in rows]

    def finish(self):
        extra = set(self.raw) - self.used
        if extra:
            raise KitError("kit:%s does not know: %s" % (self.name, ", ".join(sorted(extra))))


def _paint(a, fill="#fff"):
    out = ' fill="%s"' % a.attr("fill", fill)
    if a.text("stroke"):
        out += ' stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round"' % (
            a.attr("stroke"), _f(a.num("width", 4)))
    if a.text("filter"):
        out += ' filter="url(#%s)"' % a.attr("filter").lstrip("#")
    return out


def _place(a, inner, scale=True):
    """Outer group holds the position, inner group is free for an animation class."""
    move = "translate(%s %s)" % (_f(a.num("x")), _f(a.num("y")))
    if a.num("rot"):
        move += " rotate(%s)" % _f(a.num("rot"))
    size, flip = a.num("s", 1) if scale else 1, a.text("flip") == "1"
    if size != 1 or flip:
        move += " scale(%s %s)" % ("%.3g" % (-size if flip else size), "%.3g" % size)
    css = a.attr("class")
    return '<g transform="%s"><g%s>%s</g></g>' % (move, ' class="%s"' % css if css else "", inner)


# --- characters ----------------------------------------------------------------------------------

MOODS = ("joy", "laugh", "wow", "smug", "sleepy", "panic", "love", "dizzy", "grumpy", "sing", "cry", "focus", "wink", "shy")


def face(a):
    """Face around 0,0, about 70 wide. Put it on a body you drew yourself."""
    mood = a.pick("mood", MOODS, "joy")
    style = a.pick("style", ("dot", "round", "tall", "kawaii", "pixel"), "round")
    ink, white, blush, tongue = a.attr("ink", "#1b1430"), a.attr("white", "#fff"), a.attr("blush", ""), a.attr("tongue", "#ff6b81")
    gap = a.num("gap", 24 if style == "kawaii" else 17)
    lx, ly = a.num("look"), a.num("looky")
    line = 'fill="none" stroke="%s" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"' % ink
    closed = {"laugh": "M-8 3Q0-10 8 3", "sing": "M-8 3Q0-10 8 3", "sleepy": "M-8-2Q0 8 8-2", "shy": "M-8-1Q0-9 8-1"}

    def eye(side):
        k = -1 if side < 0 else 1
        if mood in closed or (mood == "wink" and side > 0):
            return '<path d="%s" %s/>' % (closed.get(mood, "M-8 2Q0-9 8 2"), line)
        if mood == "love":
            return '<path d="M0 10C-16-1-11-13-5-12-2-12 0-9 0-7 0-9 2-12 5-12 11-13 16-1 0 10Z" fill="#ff3860"/>'
        if mood == "dizzy":
            return '<path d="M0 0c2-3 5 0 3 3-3 4-9 1-8-4 1-7 11-8 14-1" %s/>' % line
        big = {"wow": 1.3, "panic": 1.25, "grumpy": .92, "focus": .92}.get(mood, 1)
        pupil = {"panic": .42, "wow": .7}.get(mood, 1)
        if style == "pixel":
            out = '<rect x="-6" y="%s" width="12" height="%s" fill="%s"/><rect x="-6" y="%s" width="5" height="5" fill="%s"/>' % (
                _f(-8 * big), _f(16 * big), ink, _f(-8 * big), white)
        elif style in ("dot", "kawaii"):
            r = (7.5 if style == "kawaii" else 5.5) * big
            out = '<ellipse rx="%s" ry="%s" fill="%s"/>' % (_f(r), _f(r * 1.12), ink)
            if style == "kawaii" or mood in ("wow", "panic"):
                out += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_f(-r * .3 + lx * 2), _f(-r * .4 + ly * 2), _f(r * .36), white)
        else:
            rx, ry = (11, 17) if style == "tall" else (13, 13)
            rx, ry = rx * big, ry * big
            pr = 6.5 * pupil
            out = '<ellipse rx="%s" ry="%s" fill="%s" stroke="%s" stroke-width="3"/>' % (_f(rx), _f(ry), white, ink)
            out += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_f(lx * (rx - pr)), _f(ly * (ry - pr)), _f(pr), ink)
            out += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_f(lx * (rx - pr) - 2), _f(ly * (ry - pr) - 2.5), _f(pr * .32), white)
            if mood == "smug":
                out += '<path d="M%s %sA%s %s 0 0 1 %s %sZ" fill="%s"/>' % (_f(-rx - 1), _f(-1), _f(rx + 1), _f(ry + 1), _f(rx + 1), _f(-1), a.attr("lid", ink))
        top = -21 if style == "tall" else -17
        if mood == "grumpy":
            out += '<path d="M%s %sL%s %s" %s/>' % (_f(-10 * k), _f(top + 8), _f(10 * k), _f(top - 3), line)
        elif mood == "focus":
            out += '<path d="M-10 %sH10" %s/>' % (_f(top + 5), line)
        elif mood in ("cry", "panic"):
            out += '<path d="M%s %sL%s %s" %s/>' % (_f(-9 * k), _f(top - 4), _f(9 * k), _f(top + 1), line)
        elif mood == "smug" and side > 0:
            out += '<path d="M-9 %sQ0 %s 10 %s" %s/>' % (_f(top), _f(top - 8), _f(top - 1), line)
        return out

    mouths = {
        "joy": '<path d="M-13 0H13C13 18-13 18-13 0Z" fill="%s"/><path d="M-7 10Q0 4 7 10 0 16-7 10Z" fill="%s"/>' % (ink, tongue),
        "laugh": '<path d="M-17-3H17C17 23-17 23-17-3Z" fill="%s"/><path d="M-10 11Q0 3 10 11 0 21-10 11Z" fill="%s"/>' % (ink, tongue),
        "wow": '<ellipse cy="6" rx="8" ry="11" fill="%s"/>' % ink,
        "smug": '<path d="M-10 4Q4 9 13-3" %s/>' % line,
        "sleepy": '<ellipse cy="4" rx="4.5" ry="3.5" fill="%s"/>' % ink,
        "panic": '<path d="M-16 5Q-11-3-6 5T4 5 14 5" %s/>' % line,
        "love": '<path d="M-12 0Q0 14 12 0" %s/>' % line,
        "dizzy": '<path d="M-14 6Q-9-1-4 6T6 6 14 4" %s/>' % line,
        "grumpy": '<path d="M-12 9Q0-3 12 9" %s/>' % line,
        "sing": '<path d="M-10 2C-10-8 10-8 10 2 10 18-10 18-10 2Z" fill="%s"/><path d="M-6 9Q0 4 6 9 0 14-6 9Z" fill="%s"/>' % (ink, tongue),
        "cry": '<path d="M-12 10Q0-6 12 10Z" fill="%s"/>' % ink,
        "focus": '<path d="M-10 2H8" %s/><path d="M2 2V8a5 5 0 0 0 10 0V2Z" fill="%s" stroke="%s" stroke-width="3"/>' % (line, tongue, ink),
        "wink": '<path d="M-13-1Q0 15 13-3" %s/>' % line,
        "shy": '<path d="M-6 2Q-3 6 0 2 3 6 6 2" %s/>' % line,
    }
    out = ""
    if blush or mood in ("love", "shy"):
        for k in (-1, 1):
            out += '<ellipse cx="%s" cy="13" rx="8" ry="5" fill="%s" opacity=".75"/>' % (_f(k * (gap + 12)), blush or "#ff8fa3")
    out += '<g class="k-blink">' + "".join('<g transform="translate(%s 0)">%s</g>' % (_f(s * gap), eye(s)) for s in (-1, 1)) + "</g>"
    out += '<g transform="translate(0 %s)">%s</g>' % (_f(a.num("mouth", 22 if style == "tall" else 18)), mouths[mood])
    if mood == "cry":
        out += "".join('<path class="k-drip" d="M%s 12c-6 9-6 14 0 14s6-5 0-14Z" fill="#4cc9f0"/>' % _f(k * (gap + 3)) for k in (-1, 1))
    if mood == "panic":
        out += '<path class="k-drip" d="M%s-26c-7 11-7 17 0 17s7-6 0-17Z" fill="#4cc9f0"/>' % _f(gap + 20)
    a.used.add("lid")
    return _place(a, out)


def limb(a):
    """Rubber-hose arm or leg from x1,y1 to x2,y2. bend is how far the elbow sticks out."""
    x1, y1, x2, y2 = a.nums("from", (0, 0)) + a.nums("to", (40, 40))
    bend, width, ink = a.num("bend", 20), a.num("width", 9), a.attr("ink", "#1b1430")
    dx, dy = x2 - x1, y2 - y1
    size = math.hypot(dx, dy) or 1
    cx, cy = (x1 + x2) / 2 - dy / size * bend, (y1 + y2) / 2 + dx / size * bend
    path = "M%s %sQ%s %s %s %s" % tuple(map(_f, (x1, y1, cx, cy, x2, y2)))
    out = '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (path, ink, _f(width))
    end = a.pick("end", ("none", "glove", "mitt", "shoe", "boot", "point", "thumb"), "glove")
    turn = math.degrees(math.atan2(y2 - cy, x2 - cx))
    fill = a.attr("fill", "#fff")
    edge = 'fill="%s" stroke="%s" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"' % (fill, ink)
    ends = {
        "none": "", "mitt": '<circle cx="6" r="10" %s/>' % edge,
        "glove": '<path d="M-3-8C4-14 10-13 12-9 18-14 24-9 19-5 26-5 26 3 19 3 23 8 17 12 13 8 8 13 0 12-3 8Z" %s/>' % edge,
        "point": '<path d="M-3-9C4-13 9-12 11-7L30-7C36-7 36 1 30 1L15 1C18 7 12 10 10 9 5 13-1 11-3 8Z" %s/>' % edge,
        "thumb": '<path d="M-3-8 4-9 5-24C6-30 14-29 14-22L14-9C22-10 24 9 14 10L-3 9Z" %s/>' % edge,
    }
    if end in ("shoe", "boot"):
        k = -1 if a.text("toe", "right") == "left" else 1
        body = "M-9-8H7C8-2 24-3 26 8H-9Z" if end == "shoe" else "M-9-20H8V-4C22-4 27 0 27 8H-9Z"
        tip = '<g transform="translate(%s %s) scale(%d 1)"><path d="%s" %s/></g>' % (_f(x2), _f(y2), k, body, edge)
    else:
        tip = '<g transform="translate(%s %s) rotate(%s)">%s</g>' % (_f(x2), _f(y2), _f(turn), ends[end])
    a.used.add("toe")
    css = a.attr("class")
    return "<g%s>%s</g>" % (' class="%s"' % css if css else "", out + tip)


# --- shapes --------------------------------------------------------------------------------------

def shape(a):
    """One shape around 0,0 inside a w x h box. rough= makes it hand-cut."""
    kinds = ("blob", "burst", "scallop", "star", "heart", "cloud", "splat", "flower", "drop", "bolt", "sparkle", "crown",
             "bubble", "ribbon", "leaf", "egg", "wonky", "squiggle", "arrow", "circle", "gem", "flame", "puddle", "moon")
    kind, rnd = a.pick("type", kinds, "blob"), a.rnd()
    w, h = a.num("w", 100), a.num("h", a.num("w", 100))
    n, jag = int(a.num("n", 0)), a.num("rough", 0)
    unit, curve = None, True
    if kind == "blob":
        unit = around(n or 8, lambda i: rnd.uniform(.74, 1))
    elif kind == "puddle":
        unit = [(x, y * .55 + .1) for x, y in around(n or 11, lambda i: rnd.uniform(.72, 1))]
    elif kind == "splat":
        unit = around((n or 11) * 2, lambda i: rnd.uniform(.72, 1) if i % 2 else rnd.uniform(.42, .56))
    elif kind == "burst":
        unit, curve = around((n or 14) * 2, lambda i: (1 if i % 4 else .92) if i % 2 else a.num("inner", .76)), False
    elif kind == "star":
        unit, curve = around((n or 5) * 2, lambda i: a.num("inner", .45) if i % 2 else 1), False
    elif kind == "sparkle":
        unit, curve = around((n or 4) * 2, lambda i: a.num("inner", .22) if i % 2 else 1), False
    elif kind in ("scallop", "flower", "cloud"):
        k = n or {"scallop": 14, "flower": 6, "cloud": 9}[kind]
        depth = {"scallop": .1, "flower": .38, "cloud": .2}[kind]
        unit = around(k * 8, lambda i: 1 - depth + depth * abs(math.sin(math.pi * i / 8.0)))
        if kind == "cloud":
            unit = [(x, min(y, .52)) for x, y in unit]
    elif kind == "egg":
        unit = [(x * (1 - .16 * -y), y) for x, y in around(16, 1)]
    elif kind == "wonky":
        curve = False
        unit = [(-1, -1), (-.3, -1), (.4, -1), (1, -1), (1, 0), (1, 1), (.3, 1), (-.5, 1), (-1, 1), (-1, .1)]
        jag = jag or 3
    elif kind == "circle":
        unit = around(18, 1)
    elif kind == "gem":
        unit, curve = [(-.6, -.8), (.6, -.8), (1, -.25), (0, 1), (-1, -.25)], False
    elif kind == "bolt":
        unit, curve = [(.25, -1), (-.7, .15), (-.08, .15), (-.3, 1), (.7, -.25), (.08, -.25), (.55, -1)], False
    elif kind == "crown":
        unit, curve = [(-1, .8), (-1, -.6), (-.5, .05), (0, -1), (.5, .05), (1, -.6), (1, .8)], False
    elif kind == "ribbon":
        unit, curve = [(-1, -.6), (1, -.6), (.8, 0), (1, .6), (-1, .6), (-.8, 0)], False
    elif kind == "arrow":
        unit, curve = [(-1, -.28), (.2, -.28), (.2, -.8), (1, 0), (.2, .8), (.2, .28), (-1, .28)], False
    drawn = {   # drawn by hand on a 2 x 2 box
        "heart": "M0 .95C-1.35 0-1-1-.45-.95-.15-.93 0-.7 0-.5 0-.7.15-.93.45-.95 1-1 1.35 0 0 .95Z",
        "drop": "M0-1C.35-.4.75-.1.75.35.75.75.4 1 0 1S-.75.75-.75.35C-.75-.1-.35-.4 0-1Z",
        "leaf": "M-1 1C-1-.4-.2-1 1-1 1 .3.3 1-1 1Z",
        "moon": "M.35-1C-.5-.95-1-.4-1 .1-1 .7-.45 1 .1 1 .5 1 .8.8 1 .5.2.6-.2.1-.15-.4-.1-.7.1-.9.35-1Z",
        "flame": "M0-1C.2-.5.8-.2.8.4.8.8.45 1 0 1S-.8.8-.8.4C-.8.1-.6-.1-.5-.35-.35-.2-.25-.1-.2-.1-.3-.5-.2-.8 0-1Z",
        "bubble": "M-.8-1H.8C.95-1 1-.9 1-.75V.3C1 .5.95.55.8.55H-.2L-.65 1-.6.55H-.8C-.95.55-1 .5-1 .3V-.75C-1-.9-.95-1-.8-1Z",
    }
    paint = _paint(a)
    if kind == "squiggle":
        k = n or 5
        points = [(-w / 2 + w * i / k, (h / 2 if i % 2 else -h / 2)) for i in range(k + 1)]
        body = '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (
            smooth(points, False), a.attr("fill", "#fff"), _f(a.num("width", 6)))
    elif kind in drawn:
        body = '<path transform="scale(%s %s)" vector-effect="non-scaling-stroke" d="%s"%s/>' % ("%.4g" % (w / 2), "%.4g" % (h / 2), drawn[kind], paint)
    else:
        points = [(x * w / 2, y * h / 2) for x, y in unit]
        points = rough(points, jag, rnd) if jag else points
        body = '<path d="%s"%s/>' % (smooth(points) if curve else poly(points), paint)
    for key in ("n", "inner", "rough", "seed", "width"):
        a.used.add(key)
    return _place(a, body)


def rays(a):
    """Sunburst wedges from 0,0. Spins well."""
    n, r = int(a.num("n", 16)), a.num("r", 500)
    d = ""
    for i in range(n):
        p = [(math.cos(t) * r, math.sin(t) * r) for t in (2 * math.pi * i / n, 2 * math.pi * (i + a.num("share", .5)) / n)]
        d += "M0 0L%sL%sZ" % (_pt(p[0]), _pt(p[1]))
    return _place(a, '<path d="%s"%s/>' % (d, _paint(a)))


def ground(a):
    """Rolling land, waves or drips across the canvas, filled down to 640. y is the edge."""
    kind, rnd = a.pick("type", ("hills", "waves", "drips", "grass", "city", "torn"), "hills"), a.rnd()
    y, amp, n = a.num("y", 480), a.num("amp", 18), int(a.num("n", 6))
    xs = [-20 + 400.0 * i / n for i in range(n + 1)]
    if kind == "hills":
        top = smooth([(x, y + rnd.uniform(-amp, amp)) for x in xs], False)
    elif kind == "waves":
        step = 400.0 / n
        top = "M-20 %s" % _f(y) + "".join("Q%s %s %s %s" % (_f(-20 + step * (i + .5)), _f(y - 2 * amp), _f(-20 + step * (i + 1)), _f(y)) for i in range(n))
    elif kind == "drips":
        step = 400.0 / n
        top = "M-20 %s" % _f(y)
        for i in range(n):
            x, d = -20 + step * i, rnd.uniform(.4, 1.6) * amp
            top += "V%sa%s %s 0 0 0 %s 0V%sa%s %s 0 0 1 %s 0" % (
                _f(y + d), _f(step * .3), _f(step * .3), _f(step * .6), _f(y), _f(step * .2), _f(step * .2), _f(step * .4))
        css = a.attr("class")
        return '<g%s><path d="%sV-20H-20Z"%s/></g>' % (' class="%s"' % css if css else "", top, _paint(a))
    elif kind == "grass":
        points = []
        for i in range(n * 8):
            x = -20 + 400.0 * i / (n * 8)
            points += [(x, y), (x + 200.0 / (n * 8) + rnd.uniform(-3, 3), y - rnd.uniform(.4, 1) * amp)]
        top = poly(points + [(380, y)], False)
    elif kind == "city":
        points, x = [], -20
        while x < 380:
            w, h = rnd.uniform(24, 52), rnd.uniform(.2, 1) * amp * 5
            points += [(x, y - h), (x + w, y - h)]
            x += w
        top = poly(points, False)
    else:
        top = poly([(-20 + i * 8, y + rnd.uniform(-amp, amp) * .5) for i in range(51)], False)
    css = a.attr("class")
    body = '<path d="%sV660H-20Z"%s/>' % (top + ("H380" if kind != "grass" else ""), _paint(a))
    return '<g%s>%s</g>' % (' class="%s"' % css if css else "", body)


# --- surfaces ------------------------------------------------------------------------------------

def pattern(a):
    """<pattern> definition. Use it with fill="url(#id)"."""
    kinds = ("checker", "dots", "stripes", "waves", "gingham", "terrazzo", "scales", "zigzag", "plus", "flowers", "stars",
             "grid", "bricks", "confetti", "hearts", "halftone", "leopard", "tiles")
    kind, rnd, z = a.pick("type", kinds, "dots"), a.rnd(), a.num("size", 24)
    bg, c1, c2 = a.attr("a", "#ffd60a"), a.attr("b", "#ff4d8d"), a.attr("c", "") or a.attr("b", "#ff4d8d")
    h, body = z, ""
    if kind == "checker":
        body = '<path d="M0 0H{0}V{0}H0ZM{0} {0}H{1}V{1}H{0}Z" fill="{2}"/>'.format(_f(z / 2), _f(z), c1)
    elif kind in ("dots", "halftone"):
        r = z * (.22 if kind == "dots" else .3)
        body = "".join('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_f(z * x), _f(z * y), _f(r * k), c) for x, y, k, c in (
            (.25, .25, 1, c1), (.75, .75, 1 if kind == "dots" else .55, c2)))
    elif kind == "stripes":
        body = '<rect width="%s" height="%s" fill="%s"/>' % (_f(z / 2), _f(z), c1)
    elif kind == "waves":
        body = '<path d="M0 {0}Q{1} {2} {3} {0}T{4} {0}" fill="none" stroke="{5}" stroke-width="{6}"/>'.format(
            _f(z * .5), _f(z * .25), _f(0), _f(z * .5), _f(z), c1, _f(z * .2))
    elif kind == "gingham":
        body = '<path d="M0 0H{0}V{1}H0ZM0 0H{1}V{0}H0Z" fill="{2}" fill-opacity=".5" fill-rule="nonzero"/><rect width="{0}" height="{0}" fill="{2}"/>'.format(
            _f(z / 2), _f(z), c1)
    elif kind in ("terrazzo", "confetti"):
        z = h = z * 4
        for i in range(20):   # one per cell of a 5x4 board, so no clumps and nothing is cut at the tile edge
            x, y = (i % 5 + rnd.uniform(.4, .6)) * z / 5, (i // 5 + rnd.uniform(.42, .58)) * z / 4
            c = (c1, c2, a.attr("d", "#fff"))[(i + i // 5) % 3]
            if kind == "terrazzo":
                d = poly([(x + px, y + py) for px, py in around(5, lambda _i: rnd.uniform(.045, .085) * z)])
                body += '<path d="%s" fill="%s"/>' % (d, c)
            else:
                body += '<rect x="%s" y="%s" width="%s" height="%s" rx="1.5" fill="%s" transform="rotate(%d %s %s)"/>' % (
                    _f(x - z * .055), _f(y - z * .022), _f(z * .11), _f(z * .045), c, rnd.randrange(180), _f(x), _f(y))
    elif kind == "scales":
        r = z / 2
        for x, y, c in ((0, h, c2), (z, h, c2), (r, h / 2, c1), (0, 0, c2), (z, 0, c2)):
            body += '<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s"/>' % (_f(x), _f(y), _f(r), c, bg, _f(z * .08))
    elif kind == "zigzag":
        body = '<path d="M0 {0}L{1} {2}L{3} {0}" fill="none" stroke="{4}" stroke-width="{5}" stroke-linejoin="round" stroke-linecap="square"/>'.format(
            _f(z * .7), _f(z / 2), _f(z * .3), _f(z), c1, _f(z * .18))
    elif kind == "grid":
        body = '<path d="M0 0H%sM0 0V%s" stroke="%s" stroke-width="%s"/>' % (_f(z), _f(z), c1, _f(max(1.5, z * .08)))
    elif kind == "bricks":
        h = z / 2
        body = '<path d="M0 0H{0}M0 {1}H{0}M0 0V{1}M{2} {1}V{3}" stroke="{4}" stroke-width="2"/>'.format(_f(z), _f(h / 2), _f(z / 2), _f(h), c1)
    elif kind == "tiles":
        q = z / 2
        body = '<path d="M0 0H{0}A{0} {0} 0 0 1 0 {0}ZM{1} {1}H{0}A{0} {0} 0 0 1 {1} {0}Z" fill="{2}"/><circle cx="{3}" cy="{4}" r="{5}" fill="{6}"/>'.format(
            _f(q), _f(z), c1, _f(z * .75), _f(z * .25), _f(z * .14), c2)
    elif kind == "leopard":
        z = h = z * 3
        for i in range(9):
            x, y = ((i % 3) + .5) * z / 3, ((i // 3) + .5) * z / 3
            r = z * .1
            pts = [(x + px, y + py) for px, py in around(7, lambda _i: rnd.uniform(.7, 1.1) * r)]
            body += '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s"/>' % (
                smooth(pts), c2, c1, _f(z * .035), _f(r * 1.5), _f(r * .5))
    else:
        glyph = {"plus": poly([(-.3, -1), (.3, -1), (.3, -.3), (1, -.3), (1, .3), (.3, .3), (.3, 1), (-.3, 1), (-.3, .3), (-1, .3), (-1, -.3), (-.3, -.3)]),
                 "hearts": "M0 .95C-1.35 0-1-1-.45-.95-.15-.93 0-.7 0-.5 0-.7.15-.93.45-.95 1-1 1.35 0 0 .95Z",
                 "stars": "M" + "L".join("%.2f %.2f" % p for p in around(10, lambda i: .45 if i % 2 else 1)) + "Z",
                 "flowers": "M" + "L".join("%.2f %.2f" % p for p in around(40, lambda i: .55 + .45 * abs(math.sin(math.pi * i / 8.0)))) + "Z"}[kind]
        if kind == "plus":
            glyph = "M-.3-1H.3V-.3H1V.3H.3V1H-.3V.3H-1V-.3H-.3Z"
        for x, y, c in ((.25, .25, c1), (.75, .75, c2)):
            body += '<path transform="translate(%s %s) scale(%s)" d="%s" fill="%s"/>' % (_f(z * x), _f(z * y), _f(z * .17), glyph, c)
            if kind == "flowers":
                body += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (_f(z * x), _f(z * y), _f(z * .06), bg)
    for key in ("seed", "c", "d"):
        a.used.add(key)
    return '<pattern id="%s" width="%s" height="%s" patternUnits="userSpaceOnUse" patternTransform="rotate(%s)"><rect width="%s" height="%s" fill="%s"/>%s</pattern>' % (
        a.attr("id", "pattern"), _f(z), _f(h), _f(a.num("rot")), _f(z), _f(h), bg, body)


def material(a):
    """<filter> definition. Use it with filter="url(#id)" on a group. Changes what things are made of."""
    kind = a.pick("type", ("sticker", "clay", "wobble", "crayon", "grain", "paper", "neon", "offset"), "sticker")
    c, z, seed = a.attr("color", ""), a.num("size", 0), int(a.num("seed", 3))
    big = 'x="-20%" y="-20%" width="140%" height="140%"'
    body = {
        # White die-cut edge plus a soft drop shadow.
        "sticker": '<feMorphology in="SourceAlpha" operator="dilate" radius="{z}" result="e"/><feFlood flood-color="{c}"/><feComposite in2="e" operator="in" result="edge"/>'
                   '<feDropShadow in="edge" dx="1" dy="3" stdDeviation="1.6" flood-opacity=".35" result="s"/><feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge>',
        # Puffy, lit from the top left, like modelling clay or a balloon.
        "clay": '<feGaussianBlur in="SourceAlpha" stdDeviation="{z}" result="b"/><feSpecularLighting in="b" surfaceScale="5" specularConstant=".55" specularExponent="26" lighting-color="#fff" result="l">'
                '<fePointLight x="60" y="-120" z="260"/></feSpecularLighting><feComposite in="l" in2="SourceAlpha" operator="in" result="hi"/>'
                '<feOffset in="b" dx="{z}" dy="{z}" result="o"/><feComposite in="SourceAlpha" in2="o" operator="out" result="rim"/><feFlood flood-color="#fff" flood-opacity=".22"/><feComposite in2="rim" operator="in" result="light"/>'
                '<feOffset in="b" dx="-{z}" dy="-{z}" result="p"/><feComposite in="SourceAlpha" in2="p" operator="out" result="low"/><feFlood flood-color="#200030" flood-opacity=".3"/><feComposite in2="low" operator="in" result="dark"/>'
                '<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="dark"/><feMergeNode in="light"/><feMergeNode in="hi"/></feMerge>',
        "wobble": '<feTurbulence type="fractalNoise" baseFrequency=".03" numOctaves="2" seed="{s}"/><feDisplacementMap in="SourceGraphic" scale="{z}" xChannelSelector="R" yChannelSelector="G"/>',
        "crayon": '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="{s}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="{z}" result="d"/>'
                  '<feColorMatrix in="n" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -7 5.3" result="h"/><feComposite in="d" in2="h" operator="in"/>',
        "grain": '<feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="{s}"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 {z} -.3"/><feComposite in2="SourceAlpha" operator="in" result="g"/>'
                 '<feBlend in="SourceGraphic" in2="g" mode="multiply"/>',
        # Cut paper: hard little shadow under each piece the filter is applied to.
        "paper": '<feDropShadow dx="{z}" dy="{z}" stdDeviation="{h}" flood-color="{c}" flood-opacity=".38"/>',
        "neon": '<feGaussianBlur in="SourceGraphic" stdDeviation="{z}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>',
        # Misregistered print: a solid colour copy peeks out behind.
        "offset": '<feOffset in="SourceAlpha" dx="{z}" dy="{h}" result="o"/><feFlood flood-color="{c}"/><feComposite in2="o" operator="in" result="k"/><feMerge><feMergeNode in="k"/><feMergeNode in="SourceGraphic"/></feMerge>',
    }[kind]
    default = {"sticker": 5, "clay": 4, "wobble": 7, "crayon": 3, "grain": .8, "paper": 3, "neon": 5, "offset": 6}[kind]
    z = z or default
    fill = c or {"sticker": "#fff", "offset": "#ff2e63"}.get(kind, "#200030")
    return '<filter id="%s" %s color-interpolation-filters="sRGB">%s</filter>' % (
        a.attr("id", kind), big, body.format(z=_f(z), h=_f(z / 2), c=fill, s=seed))


# --- things that carry data ----------------------------------------------------------------------

def _refs(a):
    refs = [r for r in a.attr("use").split() if r]
    if not refs or any(not r.startswith("#") for r in refs):
        raise KitError('kit:%s needs use="#id" of a <symbol> or <g> you drew' % a.name)
    return refs


def _copy(ref, x, y, i, sx=1.0, sy=None, rot=0, css="", top=False):
    move = "translate(%s %s)" % (_f(x), _f(y)) + (" rotate(%s)" % _f(rot) if rot else "")
    sy = sx if sy is None else sy
    if sx != 1 or sy != 1:
        move += " scale(%s %s)" % ("%.3g" % sx, "%.3g" % sy)
    names = " ".join(x for x in (css, "k-top" if top else "") if x)
    return '<g transform="%s"><g%s style="--i:%d"><use href="%s"/></g></g>' % (move, ' class="%s"' % names if names else "", i, ref)


def _count(a):
    n, per = a.number("n"), a.num("per", 1)
    k = int(math.ceil(n / per)) if n else 0
    if k > 400:
        raise KitError("kit:%s would draw %d copies. Set per=%d and say in the story what one stands for" % (a.name, k, 10 ** len(str(k // 100))))
    return k


def each(a):
    """One copy of your drawing per value. Draw it standing on 0,0 (feet at the origin), about 100 tall."""
    values, refs, css = a.series(), _refs(a), a.attr("class")
    x, y, w = a.num("x", 24), a.num("y", 480), a.num("w", 312)
    by = a.pick("by", ("scale", "stretch", "stack", "lift"), "scale")
    lo, hi, top = a.num("min", .15), a.num("max", 1), max(values) or 1
    first, last = int(a.num("from", 0)), int(a.num("to", len(values) - 1))
    if not 0 <= first <= last < len(values):
        raise KitError("kit:each from= and to= are positions 0 to %d" % (len(values) - 1))
    a.used.update(("from", "to"))
    shown = range(first, last + 1)
    x, step, out = x - first * w / float(len(shown)), w / float(len(shown)), ""
    for i in shown:
        v = values[i]
        px, share, best, ref = x + step * (i + .5), v / float(top), v == max(values) and v > 0, refs[i % len(refs)]
        if by == "stack":
            k = int(math.ceil(v / a.num("per", 1)))
            if k > 60:
                raise KitError("kit:each stack of %d is too tall, raise per=" % k)
            for j in range(k):
                out += _copy(refs[j % len(refs)], px, y - j * a.num("step", 14), i + j, hi, css=css, top=best and j == k - 1)
        elif by == "lift":
            out += _copy(ref, px, y - share * a.num("h", 220), i, hi, css=css, top=best)
        else:
            size = lo + (hi - lo) * share if v else lo * .6
            out += _copy(ref, px, y, i, hi if by == "stretch" else size, size, css=css, top=best)
    for key in ("per", "step", "h"):
        a.used.add(key)
    label = a.text("label")
    if label:
        rows = {"month": lambda i: a.show(i + 1, "month", a.lang)[:1], "weekday": lambda i: a.show(i, "weekday", a.lang)[:3],
                "hour": lambda i: "%02d" % i if i % 6 == 0 else "", "value": lambda i: a.show(values[i], "", a.lang)}
        if label not in rows:
            raise KitError("kit:each label: choose from %s" % ", ".join(sorted(rows)))
        for i in shown:
            out += '<text class="k-label" x="%s" y="%s" text-anchor="middle" fill="%s">%s</text>' % (
                _f(x + step * (i + .5)), _f(y + a.num("gap", 20)), a.attr("ink", "#1b1430"), html.escape(rows[label](i)))
    a.used.update(("gap", "ink"))
    return out


def ring(a):
    """One copy per value around a circle, pointing outwards. Draw it standing on 0,0 and growing up."""
    values, refs, css = a.series(), _refs(a), a.attr("class")
    lo, hi, top, r = a.num("min", .2), a.num("max", 1), max(values) or 1, a.num("r", 60)
    by, out = a.pick("by", ("scale", "stretch"), "stretch"), ""
    for i, v in enumerate(values):
        turn = a.num("start", 0) + 360.0 * i / len(values)
        t, size = math.radians(turn - 90), lo + (hi - lo) * v / float(top)
        out += _copy(refs[i % len(refs)], math.cos(t) * r, math.sin(t) * r, i, hi if by == "stretch" else size, size, turn, css, v == max(values) and v > 0)
    return _place(argless(a), out)


def argless(a):
    """The class went to the copies, so the wrapper must not repeat it."""
    a.raw = dict(a.raw, **{"class": ""})
    return a


def scatter(a):
    """n copies spread over a box without piling up. n is a stats path, or a plain number for decoration."""
    refs, css, rnd, k = _refs(a), a.attr("class"), a.rnd(), _count(a)
    x, y, w, h = a.nums("box", (20, 120, 320, 360))
    lo, hi, tilt = a.num("min", .8), a.num("max", 1.2), a.num("tilt", 20)
    spots = []
    for _ in range(k):
        tries = [(x + rnd.random() * w, y + rnd.random() * h) for _t in range(12 if k < 150 else 5)]
        spots.append(max(tries, key=lambda p: min([math.hypot(p[0] - q[0], p[1] - q[1]) for q in spots[-120:]] or [1e9])))
    spots.sort(key=lambda p: p[1])   # nearer things last, so they overlap correctly
    return "".join(_copy(refs[rnd.randrange(len(refs))], px, py, i, rnd.uniform(lo, hi), None, rnd.uniform(-tilt, tilt), css)
                   for i, (px, py) in enumerate(spots))


def pile(a):
    """n copies heaped up from the floor. x,y is the middle of the floor, w its width, cell the size of one."""
    refs, css, rnd, k = _refs(a), a.attr("class"), a.rnd(), _count(a)
    x, y, w, cell = a.num("x", 180), a.num("y", 560), a.num("w", 280), a.num("cell", 26)
    heap = a.pick("shape", ("heap", "box"), "heap") == "heap"
    out, row, left = "", 0, k
    while left > 0:
        fit = max(1, int((w - (row * cell * .9 if heap else 0)) / cell))
        fit -= 0 if heap or not row % 2 else 1
        here = min(max(1, fit), left)
        for j in range(here):
            px = x + (j - (here - 1) / 2.0) * cell + rnd.uniform(-.12, .12) * cell
            out += _copy(refs[rnd.randrange(len(refs))], px, y - (row + .5) * cell * .86, k - left + j, a.num("s", 1), None,
                         rnd.uniform(-1, 1) * a.num("tilt", 25), css)
        left -= here
        row += 1
        if row > 80:
            raise KitError("kit:pile of %d does not fit, try cell=%d, a larger w or per=" % (k, max(4, int(math.sqrt(w * 220 / float(k))))))
    a.used.add("tilt")
    return out


def field(a):
    """n copies in strict order, never at random: a spiral like a sunflower head, a grid, a ring or an arc of rows."""
    refs, css, k = _refs(a), a.attr("class"), _count(a)
    shape = a.pick("shape", ("spiral", "grid", "ring", "arc"), "spiral")
    x, y, w, lo, hi = a.num("x", 180), a.num("y", 320), a.num("w", 280), a.num("min", 1), a.num("max", 1)
    last, cols = a.attr("last"), int(a.num("cols", 0)) or max(1, int(math.ceil(math.sqrt(k))))
    inner, sweep, aim, out, spots = a.num("inner", 0), a.num("sweep", 180), a.text("aim") == "1", "", []
    if shape == "spiral":
        for i in range(k):
            r, t = inner + (w / 2.0 - inner) * math.sqrt((i + .5) / k), math.radians(i * 137.508)
            spots.append((math.cos(t) * r, math.sin(t) * r, math.degrees(t) + 90))
    elif shape == "grid":
        step, rows = w / float(cols), int(math.ceil(k / float(cols)))
        spots = [((i % cols + .5) * step - w / 2.0, (i // cols + .5) * a.num("row", step), 0) for i in range(k)]
        spots = [(px, py - rows * a.num("row", step) / 2.0, t) for px, py, t in spots]
    else:   # concentric rows, filled from the inside, each row as wide as its circumference allows
        turn, rows = 360.0 if shape == "ring" else sweep, int(a.num("rows", 4))
        radii = [inner + (w / 2.0 - inner) * (j + 1) / rows for j in range(rows)]
        left, room = k, float(sum(radii))
        for j, r in enumerate(radii):
            here = left if j == rows - 1 else int(round(k * r / room))
            left -= here
            for i in range(here):
                t = -90 - turn / 2.0 + turn * ((i + .5) / here)
                spots.append((math.cos(math.radians(t)) * r, math.sin(math.radians(t)) * r, t + 90))
    for i, (px, py, t) in enumerate(spots):
        size = lo + (hi - lo) * i / float(max(1, k - 1))
        out += _copy(last if last and i == k - 1 else refs[i % len(refs)], px, py, i, size, None, t if aim else 0, css, i == k - 1)
    a.used.update(("row", "sweep", "inner", "rows", "cols", "aim"))
    a.raw.update(x=_f(x), y=_f(y))
    return _place(argless(a), out)


def _lines(a, paths, close=""):
    css, body, fill = a.attr("class"), "", a.attr("fill", "none")
    for i, d in enumerate(paths):
        if close and fill != "none":   # an open line cannot carry its own fill: that would cut straight across
            body += '<path d="%s%s" fill="%s"/>' % (d, close, fill)
        body += '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round" pathLength="1" style="--i:%d"%s/>' % (
            d, "none" if close else fill, a.attr("stroke", "#fff"), _f(a.num("width", 1.2)), i, ' class="%s"' % css if css else "")
    return body


def contour(a):
    """Nested closed lines, like tree rings or a map: round inside, shaped by the values at the rim (first value at the top)."""
    values, n, r, h = a.series(), int(a.num("n", 9)), a.num("r", 60), a.num("h", 70)
    top, inner = float(max(values) or 1), a.num("inner", 8)
    if not 1 <= n <= 40:
        raise KitError("kit:contour n= is 1 to 40 lines")
    paths = []
    for j in range(1, n + 1):
        t = j / float(n)
        paths.append(smooth(around(len(values), lambda i: inner + (r - inner) * t + h * values[i] / top * t * t)))
    body = _lines(a, paths)
    return _place(argless(a), body)


def strata(a):
    """Parallel lines under the shape of the values, calming down with depth: sea, hills, cloth, sediment."""
    values, points = _curve(a)
    n, step, base = int(a.num("n", 14)), a.num("step", 12), a.num("y", 480)
    if not 1 <= n <= 60:
        raise KitError("kit:strata n= is 1 to 60 lines")
    paths = []
    for j in range(n):
        ease = (1 - j / float(n)) ** a.num("calm", 1.4)
        paths.append(smooth([(px, base - (base - py) * ease + j * step) for px, py in points], False))
    a.used.update(("calm", "fill"))
    return "<g>%s</g>" % _lines(a, paths, "V%sH%sZ" % (_f(base + n * step), _f(points[0][0])))


def _curve(a):
    values = a.series()
    x, y, w, h, top = a.num("x", 0), a.num("y", 480), a.num("w", 360), a.num("h", 200), max(values) or 1
    if a.text("on") == "each":   # same columns as kit:each with this x and w
        x, w = x + w / (2.0 * len(values)), w - w / float(len(values))
    return values, [(x + w * i / float(len(values) - 1), y - h * v / float(top)) for i, v in enumerate(values)]


def ride(a):
    """A smooth line through the values: hill, wave, roller coaster, tentacle. close=1 fills it down to 640."""
    _values, points = _curve(a)
    d, css = smooth(points, False), a.attr("class")
    if a.text("close") == "1":
        d += "V660H%sZ" % _f(points[0][0])
        body = '<path d="%s"%s/>' % (d, _paint(a))
    else:
        body = '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" pathLength="1"%s/>' % (
            d, a.attr("stroke", "#fff"), _f(a.num("width", 8)), ' stroke-dasharray="%s"' % a.attr("dash") if a.text("dash") else "")
    a.used.update(("fill", "stroke", "width", "dash", "filter"))
    return "<g%s>%s</g>" % (' class="%s"' % css if css else "", body)


def at(a):
    """Transform that puts something on a ride. Use inside transform="..." with the same data, x, y, w and h."""
    values, points = _curve(a)
    where = a.text("i", "top")
    i = {"top": values.index(max(values)), "low": values.index(min(values)), "last": len(values) - 1}.get(where)
    if i is None:
        i = int(a.num("i"))
    if not 0 <= i < len(points):
        raise KitError("kit:at i=%s is outside the data" % where)
    p, q = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
    turn = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) if a.text("lean") == "1" else 0
    a.used.add("lean")
    return "translate(%s %s)%s" % (_f(points[i][0] + a.num("dx")), _f(points[i][1] + a.num("dy")), " rotate(%s)" % _f(turn) if turn else "")


# --- lettering -----------------------------------------------------------------------------------

def _words(a):
    if a.text("value"):
        path, _, fmt = a.text("value").partition("|")
        value = a._walk(path)
        if value is None or isinstance(value, (dict, list, bool)):
            raise KitError("kit:%s: %s is not a single value" % (a.name, path))
        return a.show(value, fmt, a.lang)
    return a.text("text")


def letters(a):
    """HTML: every letter is its own element, so lettering can bounce, tilt and change colour."""
    text, colours, tilt, rnd = _words(a), a.text("colors").split(), a.num("tilt", 0), a.rnd()
    css, out, i = a.attr("class", "k-jelly"), "", 0
    for word in text.split(" "):
        out += '<span class="k-word">'
        for ch in word:
            style = "--i:%d" % i
            if colours:
                style += ";color:" + html.escape(colours[i % len(colours)], quote=True)
            turn = ' style="rotate:%sdeg"' % _f(rnd.uniform(-tilt, tilt)) if tilt else ""
            out += '<span class="k-turn"%s><b class="%s" style="%s">%s</b></span>' % (turn, css, style, html.escape(ch))
            i += 1
        out += "</span> "
    return '<span class="k-letters" role="text" aria-label="%s"><span aria-hidden="true">%s</span></span>' % (html.escape(text, quote=True), out.strip())


def curve(a):
    """SVG text along an arc through w at height bend (positive bends up)."""
    text, ident = _words(a), a.attr("id")
    if not ident:
        raise KitError("kit:curve needs id=")
    w, bend = a.num("w", 280), a.num("bend", 40)
    out = '<path id="%s" d="M%s 0Q0 %s %s 0" fill="none"/><text text-anchor="middle" style="font-family:\'%s\';font-size:%spx"%s><textPath href="#%s" startOffset="50%%">%s</textPath></text>' % (
        ident, _f(-w / 2), _f(-bend * 2), _f(w / 2), a.attr("font", "Fredoka"), _f(a.num("size", 34)), _paint(a, "#1b1430"), ident, html.escape(text))
    return _place(a, out)


GENERATORS = {"face": face, "limb": limb, "shape": shape, "rays": rays, "ground": ground, "pattern": pattern, "material": material,
              "each": each, "ring": ring, "field": field, "contour": contour, "strata": strata, "scatter": scatter, "pile": pile, "ride": ride, "at": at, "letters": letters, "curve": curve}
SPEAKS = {"letters", "curve"}


def expand(source, stats, lang, show):
    """Replace every kit tag. Returns (source, problems)."""
    problems = []

    def put(match):
        name = match.group(1)
        if name not in GENERATORS:
            problems.append("unknown kit:%s, choose from: %s" % (name, ", ".join(sorted(GENERATORS))))
            return ""
        args = Args(name, match.group(2) or "", stats, lang, show)
        try:
            out = GENERATORS[name](args)
            args.finish()
            return out
        except KitError as err:
            problems.append(str(err))
            return ""
    out = TAG.sub(put, source)
    for left in re.findall(r"\{\{kit:[^}]*\}\}?", out):
        problems.append("cannot read %s (use key=value, quotes around values with spaces)" % left[:70])
    return out, problems


def typed_text(source):
    """Text the model typed into lettering tags: it must obey the same number rule as the rest."""
    out = []
    for match in TAG.finditer(source):
        if match.group(1) in SPEAKS:
            got = re.search(r"\btext=(?:\"([^\"]*)\"|([^\s\"}]+))", match.group(2) or "")
            if got:
                out.append(got.group(1) or got.group(2) or "")
    return out
