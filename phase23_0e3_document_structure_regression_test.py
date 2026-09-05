from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT / "workspace.html"

def test_no_content_after_html_close():
    html = WORKSPACE.read_text(encoding="utf-8", errors="replace")
    idx = html.lower().rfind("</html>")
    assert idx >= 0, "DOCUMENT_STRUCTURE_REGRESSION: </html> missing"
    trailing = html[idx + len("</html>"):].strip()
    assert not trailing, (
        "DOCUMENT_STRUCTURE_REGRESSION: non-whitespace content exists after "
        f"</html> ({len(trailing)} chars)"
    )

if __name__ == "__main__":
    test_no_content_after_html_close()
