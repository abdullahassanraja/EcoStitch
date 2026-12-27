# AI V1 Sprint 0 workspace

Original: sibling `EcoStitch-main`, branch `main`, API 8000, web 8080.
AI V1: this worktree, branch `ai-v1/sprint-0`, API 8001, web 8081.
The original code checkpoint is `fba4479`, tagged `checkpoint/pre-ai-v1`.

## Start

Use Python 3.11. Create `.venv` and install `requirements-sprint0.lock.txt`.
Copy `.env.ai-v1.example` to `.env`, then run `./Start-AI-V1.ps1` in PowerShell.
The launcher refuses occupied ports rather than stopping existing processes.
Process IDs and logs are saved under ignored `docs/runtime/`.
The first cold start may take several minutes while pymatting/Numba compiles its cache.

The original launcher remains `../EcoStitch-main/Start-EcoStitch.ps1`.
Neither the AI V1 launcher nor its tests change the original environment or source.

## Isolation

- Separate `.venv/` and `.env`; original credentials are not copied.
- Separate `data/ecostitch.sqlite3`; new accounts are independent.
- Uploads under `data/files/originals/`; generated cutouts, previews and exports stay under this worktree's `data/files/`.
- Separate `artifacts/` for future integration outputs, ignored by Git.
- Distinct session/OAuth cookies prevent two loopback ports overwriting each other's sessions.
- `web/runtime-config.js` directs AI V1 requests to port 8001.
- Email and Google sign-in remain disabled until credentials for AI V1 are configured.
- No YOLO or CLIP models are loaded in Sprint 0.

Model package locations and archive hashes are recorded in `model_packages.json`.
Those archives remain external; do not commit weights or private data.

## Validation

Run `.venv/Scripts/python.exe -m unittest discover -s test -v` from this worktree.
The existing suite uses temporary SQLite directories and mocked external providers.
Run `scripts/check_sprint0.py` while both applications are running for live isolation checks.
Its fixture is saved only in the AI V1 data directory; it never registers users in the original app.
No Flutter/mobile build is required for this web/backend isolation sprint.

Sprint 1 is pending explicit Sprint 0 approval. Model performance claims will be checked
against the downloaded reports before integration; the supplied IoU figures are not newly reproduced results.
