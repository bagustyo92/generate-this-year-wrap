"""Rebuild references/web-chat-prompt.md from the engine, so the two cannot drift apart."""
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "generate-this-year-wrap")
TARGET = os.path.join(SKILL, "references", "web-chat-prompt.md")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
from yearwraplib import wrap  # noqa: E402

FENCE = "```html\n"


def render():
    with open(TARGET, encoding="utf-8") as fh:
        intro = fh.read().split(FENCE)[0]
    page = wrap.assemble(["/* STORY CSS HERE */"], ["<!-- STORIES HERE -->"], "personal", "en", "My year wrap",
                         wrap.LABELS["en"], False, mood="elegant")
    share = wrap._asset("share.js")
    page = page.replace("<script>\n" + share + "</script>",
                        "<!-- SHARE-START -->\n<script>\n" + share + "</script>\n<!-- SHARE-END -->")
    return intro + FENCE + page + "```\n"


if __name__ == "__main__":
    text = render()
    with open(TARGET, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("%s (%d KB)" % (os.path.relpath(TARGET, ROOT), len(text) // 1024))
