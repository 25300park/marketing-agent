# -*- coding: utf-8 -*-

from pathlib import Path
from api import app


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")


root = Path(__file__).parent
html = (root / "workspace.html").read_text(
    encoding="utf-8",
    errors="replace",
)

print("=== TRACK 4-G FRONTEND HARDENING CONTRACT ===")

# External production CDN dependencies must be gone.
require(
    "cdn.tailwindcss.com" not in html,
    "PHASE4G_NO_TAILWIND_CDN",
)

require(
    "cdnjs.cloudflare.com/ajax/libs/font-awesome" not in html,
    "PHASE4G_NO_FONTAWESOME_CDN",
)

# Local production assets must be referenced.
require(
    "/assets/css/app.css" in html,
    "PHASE4G_LOCAL_APP_CSS_REFERENCE",
)

require(
    "/assets/fontawesome/css/all.min.css" in html,
    "PHASE4G_LOCAL_FONTAWESOME_REFERENCE",
)

# Static serving must be bounded to public only.
static_folder = str(app.static_folder or "").replace("\\", "/")

require(
    static_folder.endswith("/public"),
    "PHASE4G_STATIC_FOLDER_PUBLIC_ONLY",
)

require(
    app.static_url_path == "/assets",
    "PHASE4G_STATIC_URL_ASSETS_ONLY",
)

# CSP must exist on the real root response.
response = app.test_client().get("/")

csp = response.headers.get(
    "Content-Security-Policy",
    "",
)

require(
    bool(csp),
    "PHASE4G_CSP_PRESENT",
)

for token in [
    "default-src 'self'",
    "connect-src 'self'",
    "img-src 'self' data:",
    "font-src 'self' data:",
    "object-src 'none'",
    "base-uri 'self'",
    "frame-ancestors 'none'",
]:
    require(
        token in csp,
        "PHASE4G_CSP_"
        + token.upper()
            .replace(" ", "_")
            .replace("'", "")
            .replace(":", ""),
    )

# Previous blocker must remain closed.
for path in [
    "/./.env",
    "/./marketing_agent_memory.db",
    "/./workspace.html",
]:
    r = app.test_client().get(path)

    require(
        r.status_code in {403, 404},
        "PHASE4G_STATIC_SECRET_BLOCK_"
        + path.replace("/", "_")
              .replace(".", "DOT")
              .upper(),
    )

print("PHASE4G_FRONTEND_HARDENING_CONTRACT = PASS")

print("=== LOCAL ASSET DELIVERY CONTRACT ===")

client = app.test_client()

for asset in [
    "/assets/css/app.css",
    "/assets/fontawesome/css/all.min.css",
]:
    response = client.get(asset)

    require(
        response.status_code == 200,
        "PHASE4G_LOCAL_ASSET_"
        + asset.replace("/", "_")
               .replace(".", "_")
               .upper(),
    )

for forbidden_path in [
    "/assets/../.env",
    "/assets/../marketing_agent_memory.db",
    "/assets/../workspace.html",
]:
    response = client.get(forbidden_path)

    require(
        response.status_code in {403, 404},
        "PHASE4G_ASSET_TRAVERSAL_BLOCK_"
        + forbidden_path.replace("/", "_")
                        .replace(".", "DOT")
                        .upper(),
    )

print("PHASE4G_LOCAL_ASSET_SECURITY = PASS")
