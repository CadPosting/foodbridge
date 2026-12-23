# foodbridge
FoodBridge: food donation coordination system

## Local interface demo on Windows

With Python 3.13 installed, open PowerShell in the project folder.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
```

See [demo accounts and walkthrough](docs/interface.md). Each run starts with 100 fictional Istanbul listings in a fresh temporary database. To run the FB-15 checks, use `.\.venv\Scripts\python.exe -m pytest -q -s tests/test_demo.py`.

## Run locally
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/flask --app foodbridge init-db   # creates instance/foodbridge.db
.venv/bin/flask --app foodbridge auth create-admin you@example.com   # first admin (asks for a password)
.venv/bin/flask --app foodbridge run --debug
.venv/bin/python -m pytest tests           # pass "tests"; the [7] in the folder path confuses pytest otherwise
```

## Hosted demo on Render
`render.yaml` sets up a free Render web service that runs `wsgi.py` with gunicorn. On Render, choose New > Blueprint, pick this repo, and enter a `DEMO_PASSWORD` when asked. Render generates the secret key itself.

The free disk is wiped whenever the service restarts or redeploys, so every boot starts with the 100 demo listings again and anything users added is gone. The demo accounts (donor@, charity@ and admin@example.com) use `DEMO_PASSWORD`, not the password in `docs/interface.md`. Anyone can register on the public site, but new accounts stay pending until an admin approves them.
