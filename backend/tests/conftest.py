"""Point the app at a throwaway data folder before anything imports it.

app.config reads PYQ_DATA_DIR once, at import time. Setting it here, in
conftest (loaded before any test module), guarantees tests never touch the
real database in backend/data/, whichever test file happens to import the
app first.
"""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="pyqlens-tests-")
os.environ["PYQ_DATA_DIR"] = _TMP
os.environ["DATABASE_URL"] = ""  # never a configured Postgres either
os.environ["FRONTEND_DIST"] = os.path.join(_TMP, "no-frontend")
os.environ["NEON_AUTH_BASE_URL"] = ""
os.environ["NEON_AUTH_JWKS_URL"] = ""
