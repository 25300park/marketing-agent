from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT / "workspace.html"

class BodyTreeParser(HTMLParser):
    VOID = {
        "area","base","br","col","embed","hr","img","input","link",
        "meta","param","source","track","wbr"
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.body_direct_children = []
        self.in_body = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attrs = dict(attrs)

        if tag == "body":
            self.in_body = True
            self.stack.append((tag, attrs))
            return

        if self.in_body and self.stack and self.stack[-1][0] == "body":
            self.body_direct_children.append({
                "tag": tag,
                "id": attrs.get("id"),
                "class": attrs.get("class", ""),
            })

        if tag not in self.VOID:
            self.stack.append((tag, attrs))

    def handle_startendtag(self, tag, attrs):
        tag = tag.lower()
        attrs = dict(attrs)
        if self.in_body and self.stack and self.stack[-1][0] == "body":
            self.body_direct_children.append({
                "tag": tag,
                "id": attrs.get("id"),
                "class": attrs.get("class", ""),
            })

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "body":
            self.in_body = False
            if self.stack and self.stack[-1][0] == "body":
                self.stack.pop()
            return

        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                self.stack = self.stack[:i]
                return


def test_operational_sections_are_not_direct_body_children():
    html = WORKSPACE.read_text(encoding="utf-8", errors="replace")
    parser = BodyTreeParser()
    parser.feed(html)

    direct_sections = [
        item
        for item in parser.body_direct_children
        if item["tag"] == "section"
    ]

    ids = [item["id"] for item in direct_sections]

    assert not direct_sections, (
        "CONSOLE_LAYOUT_REGRESSION: operational <section> nodes are direct "
        "children of flex-column <body>, which competes with the primary "
        "flex-1 workspace and can collapse it to 0px. "
        f"Direct section ids: {ids}"
    )


if __name__ == "__main__":
    try:
        test_operational_sections_are_not_direct_body_children()
    except AssertionError as exc:
        print("PHASE23_0E2_EXPECTED_RED = True")
        print(str(exc))
        raise
    else:
        print("PHASE23_0E2_EXPECTED_RED = False")
        print("Unexpected GREEN: regression is not reproduced.")
