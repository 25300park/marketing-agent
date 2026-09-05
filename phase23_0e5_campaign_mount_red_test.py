from html.parser import HTMLParser
from pathlib import Path

WORKSPACE = Path("workspace.html")
CAMPAIGN_IDS = {
    "phase4a-operations",
    "phase4b-automated-campaign-operations",
    "marketing-intelligence",
}

class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag = tag
        self.attrs = dict(attrs)
        self.parent = parent
        self.children = []

    @property
    def id(self):
        return self.attrs.get("id")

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

def descendants(node):
    for child in node.children:
        yield child
        yield from descendants(child)

def ids_under(node):
    return {n.id for n in descendants(node) if n.id}

def test_campaign_sections_are_mounted_in_operations_workspace():
    text = WORKSPACE.read_text(encoding="utf-8")
    parser = Parser()
    parser.feed(text)
    nodes = list(walk(parser.root))

    operations = next((n for n in nodes if n.id == "phase23-operations-workspace"), None)
    staging = next((n for n in nodes if n.id == "phase23-operations-staging-root"), None)

    assert operations is not None, "PRECONDITION_FAILED: #phase23-operations-workspace missing"
    assert staging is not None, "PRECONDITION_FAILED: #phase23-operations-staging-root missing"

    mounted = ids_under(operations)
    staged = ids_under(staging)

    missing = sorted(CAMPAIGN_IDS - mounted)
    still_staged = sorted(CAMPAIGN_IDS & staged)

    assert not missing and not still_staged, (
        "PHASE23_0E5_CAMPAIGN_MOUNT_RED: Campaign Operations are not yet formally mounted "
        "inside #phase23-operations-workspace. "
        f"missing_from_operations={missing}; still_in_staging={still_staged}"
    )

if __name__ == "__main__":
    test_campaign_sections_are_mounted_in_operations_workspace()
    print("PHASE23_0E5_CAMPAIGN_MOUNT_TEST = PASS")
