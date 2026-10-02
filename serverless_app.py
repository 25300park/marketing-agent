"""Vercel Flask entrypoint.

Important:
- Keep the local WSGI startup module outside this entrypoint.
- Do not call startup_runtime().
- Do not launch Waitress, supervisor processes, sockets, or background threads.
"""

from serverless_runtime import require_serverless_postgres


# Fail closed before importing the application and its persistent stores.
_serverless_database = require_serverless_postgres()

from api import app  # noqa: E402


application = app
