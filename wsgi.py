"""Production entry point for the hosted demo (Render free tier).

Render's free disk is wiped on every restart, so each boot starts from a
fresh database seeded with the FB-15 demo data. Start with one gunicorn worker:
    gunicorn --workers 1 --threads 4 --bind 0.0.0.0:$PORT wsgi:app
"""

import os

from werkzeug.security import generate_password_hash

from demo import seed_demo
from foodbridge import create_app
from foodbridge.db import get_db

# LEARN: fail fast. Without these, the app would either sign cookies with a
# random key (everyone logged out on restart) or publish the demo password
# that is written in the repo, letting anyone log in as admin.
for name in ("FOODBRIDGE_SECRET_KEY", "DEMO_PASSWORD"):
    if not os.environ.get(name):
        raise RuntimeError(f"Set the {name} environment variable before starting.")

app = create_app(
    {
        "DATABASE": os.environ.get("FOODBRIDGE_DATABASE", "/tmp/foodbridge-demo.db"),
        # LEARN: Render serves over HTTPS, so the session cookie can be HTTPS-only.
        "SESSION_COOKIE_SECURE": True,
    }
)

with app.app_context():
    db = get_db()
    # Seed only an empty database; seed_demo itself refuses to overwrite data.
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
        seed_demo()
        # Replace the repo's public demo password with the private one.
        db.execute(
            "UPDATE users SET password_hash = ?",
            (generate_password_hash(os.environ["DEMO_PASSWORD"]),),
        )
        db.commit()
