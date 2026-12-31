"""Rebuild assets/kit/fonts from the official Google Fonts repository. Needs: pip install fonttools brotli

Fonts are cut to Latin and saved as WOFF2. That is a modified version under the OFL, so only families
without a Reserved Font Name are used. Each family keeps its own OFL.txt.
"""
import io
import os
import re
import sys
import urllib.parse
import urllib.request

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "skills", "generate-this-year-wrap", "assets", "kit", "fonts")
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {   # folder: (file, axes to pin or limit)
    "bagelfatone": ("BagelFatOne-Regular.ttf", None), "cherrybombone": ("CherryBombOne-Regular.ttf", None),
    "dynapuff": ("DynaPuff[wdth,wght].ttf", {"wdth": 100, "wght": 700}), "shrikhand": ("Shrikhand-Regular.ttf", None),
    "bungee": ("Bungee-Regular.ttf", None), "rubikbubbles": ("RubikBubbles-Regular.ttf", None),
    "climatecrisis": ("ClimateCrisis[YEAR].ttf", {"YEAR": 1979}), "caveatbrush": ("CaveatBrush-Regular.ttf", None),
    "pixelifysans": ("PixelifySans[wght].ttf", {"wght": 700}), "kablammo": ("Kablammo[MORF].ttf", {"MORF": 0}),
    "grandstander": ("Grandstander[wght].ttf", {"wght": 800}), "modak": ("Modak-Regular.ttf", None),
    "darumadropone": ("DarumadropOne-Regular.ttf", None), "gasoekone": ("GasoekOne-Regular.ttf", None),
    "boldonse": ("Boldonse-Regular.ttf", None), "sourgummy": ("SourGummy[wdth,wght].ttf", {"wdth": 100, "wght": 800}),
    "delagothicone": ("DelaGothicOne-Regular.ttf", None), "rampartone": ("RampartOne-Regular.ttf", None),
    "gloock": ("Gloock-Regular.ttf", None), "youngserif": ("YoungSerif-Regular.ttf", None),
    "bodonimoda": ("BodoniModa[opsz,wght].ttf", {"opsz": 28, "wght": (400, 700)}), "brygada1918": ("Brygada1918[wght].ttf", {"wght": (400, 700)}),
    "syne": ("Syne[wght].ttf", {"wght": (400, 800)}), "familjengrotesk": ("FamiljenGrotesk[wght].ttf", {"wght": (400, 700)}),
    "bricolagegrotesque": ("BricolageGrotesque[opsz,wdth,wght].ttf", {"opsz": 48, "wdth": 100, "wght": (300, 700)}),
    "jost": ("Jost[wght].ttf", {"wght": (300, 600)}), "figtree": ("Figtree[wght].ttf", {"wght": (400, 700)}),
    "fredoka": ("Fredoka[wdth,wght].ttf", {"wdth": 100, "wght": (400, 700)}), "nunito": ("Nunito[wght].ttf", {"wght": (400, 900)}),
}
LATIN = list(range(0x20, 0x7F)) + list(range(0xA0, 0x180)) + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026,
                                                             0x20AC, 0x2192, 0x00D7, 0x2212]


def fetch(folder, name, cache):
    path = os.path.join(cache, folder + "-" + name) if cache else ""
    if path and os.path.exists(path):
        return path
    data = urllib.request.urlopen(BASE + folder + "/" + urllib.parse.quote(name), timeout=60).read()
    path = path or os.path.join(OUT, name)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def main():
    cache = sys.argv[1] if len(sys.argv) > 1 else sys.exit("usage: make_fonts.py DOWNLOAD_FOLDER")
    os.makedirs(cache, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    for folder, (name, axes) in FONTS.items():
        licence = open(fetch(folder, "OFL.txt", cache), encoding="utf-8-sig").read()
        if re.search(r"with reserved font name", licence.split("-----")[0], re.I):
            sys.exit("%s has a Reserved Font Name" % folder)
        font = TTFont(fetch(folder, name, cache))
        if axes:
            buf = io.BytesIO()
            instancer.instantiateVariableFont(font, axes).save(buf)
            font = TTFont(io.BytesIO(buf.getvalue()))   # reload, or subsetting trips on lazy tables
        options = subset.Options()
        options.flavor, options.hinting, options.layout_features = "woff2", False, ["kern", "liga", "mark", "mkmk", "ccmp"]
        options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
        cut = subset.Subsetter(options)
        cut.populate(unicodes=LATIN)
        cut.subset(font)
        font.flavor = "woff2"
        target = os.path.join(OUT, folder + ".woff2")
        font.save(target)
        with open(os.path.join(OUT, folder + ".OFL.txt"), "w", encoding="utf-8") as fh:
            fh.write(licence)
        print("%-16s %5.1f KB" % (folder, os.path.getsize(target) / 1024))


if __name__ == "__main__":
    main()
