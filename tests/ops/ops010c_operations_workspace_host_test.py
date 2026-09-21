from pathlib import Path
from html.parser import HTMLParser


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
        return set(
            self.attrs.get("class", "").split()
        )


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Node("ROOT", [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in {"meta","link","img","input","br","hr"}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                self.stack = self.stack[:index]
                return


def walk(node):
    yield node
    for child in node.children:
        yield from walk(child)


text = Path("workspace.html").read_text(
    encoding="utf-8",
    errors="ignore",
)

parser = Parser()
parser.feed(text)
all_nodes = list(walk(parser.root))

primary = next(
    (
        node
        for node in all_nodes
        if node.tag == "div"
        and {"flex","flex-1","overflow-hidden"}.issubset(node.classes)
    ),
    None,
)

assert primary is not None

host = next(
    (
        child
        for child in primary.children
        if child.id == "phase23-operations-workspace"
    ),
    None,
)

assert host is not None
assert "hidden" in host.classes
assert host.attrs.get("aria-hidden") == "true"
assert host.attrs.get("data-ops010-role") == "operations-workspace"

print("OPS010C_OPERATIONS_HOST_DIRECT_CHILD_PASS = True")
print("OPS010C_OPERATIONS_HOST_HIDDEN_DEFAULT_PASS = True")
print("OPS010C_OPERATIONS_HOST_A11Y_PASS = True")
print("OPS010C_OPERATIONS_WORKSPACE_HOST_TEST = PASS")
