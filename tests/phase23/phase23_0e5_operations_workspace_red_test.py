from html.parser import HTMLParser
from pathlib import Path

WORKSPACE = Path("workspace.html")

class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag = tag
        self.attrs = dict(attrs)
        self.parent = parent
        self.children = []

    @property
    def id(self):
        return self.attrs.get("id")

    @property
    def classes(self):
        return set((self.attrs.get("class") or "").split())

class Parser(HTMLParser):
    VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

    def __init__(self):
        super().__init__()
        self.root = Node("document", [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

def walk(node):
    yield node
    for child in node.children:
        yield from walk(child)

def test_operations_workspace_host_is_inside_primary_console():
    text = WORKSPACE.read_text(encoding="utf-8")
    parser = Parser()
    parser.feed(text)

    nodes = list(walk(parser.root))
    body = next((n for n in nodes if n.tag == "body"), None)
    assert body is not None, "PRECONDITION_FAILED: <body> not found"

    primary = next(
        (
            n for n in body.children
            if n.tag == "div"
            and {"flex", "flex-1", "overflow-hidden"}.issubset(n.classes)
        ),
        None,
    )
    assert primary is not None, (
        "PRECONDITION_FAILED: primary 3-column console wrapper "
        "(.flex.flex-1.overflow-hidden) not found as direct body child"
    )

    primary_nodes = list(walk(primary))
    operations_host = next(
        (n for n in primary_nodes if n.id == "phase23-operations-workspace"),
        None,
    )

    assert operations_host is not None, (
        "PHASE23_0E5_RED: Console has no #phase23-operations-workspace "
        "inside the primary 3-column workspace. Campaign / Publishing / System "
        "operations therefore have no formal in-console host yet."
    )

if __name__ == "__main__":
    test_operations_workspace_host_is_inside_primary_console()
    print("PHASE23_0E5_OPERATIONS_WORKSPACE_TEST = PASS")
