# Nexus Intelligence Portfolio

An integrated portfolio of four independent applications: NEXUS, SENTINEL, RELOCITY, and LDP.

> **Portfolio/demo project.** Some integrations and financial-risk screens use illustrative or sample data. The NEXUS neural router classifies task intent and routes requests; it is not a general-purpose language model and does not make business or financial decisions.

## Projects

| Project | Focus | Entry point |
|---|---|---|
| [NEXUS](NEXUS/README.md) | Local intelligence orchestration, Dock adapters, and shared retrieval | `NEXUS/` |
| SENTINEL | Customer churn risk estimates and model evaluation | `Sentinel/` |
| RELOCITY | Desktop reading, archive, and knowledge tools | `Relocity/` |
| LDP | Loan-default risk interface prototype | `LDP/` |

## Demonstrations

See [the demo gallery](docs/demos/README.md) for short project walkthroughs, interface captures, and feature notes. Demos should use synthetic/example content only.

## Run locally

NEXUS needs Python, FastAPI/Uvicorn, PyTorch, NumPy, and scikit-learn. SENTINEL has separate dependencies in `Sentinel/requirements.txt`.

1. Start SENTINEL from its folder: `python -m uvicorn app:app --host 127.0.0.1 --port 8001`
2. From the portfolio root, start NEXUS: `python -m uvicorn NEXUS.backend.main:app --host 127.0.0.1 --port 8000`
3. Serve NEXUS's static frontend from `NEXUS/` on port 4173 and open `http://127.0.0.1:4173/`.

The RELOCITY Dock adapter reads its local archive database. LDP's connected adapter currently serves demo records, not a trained credit model.

## Data and privacy

Datasets, trained model binaries, and the local RELOCITY archive database are excluded from this public-source snapshot. This keeps local records/data out of Git and means the submitted repository does not include those runtime artifacts. Use only synthetic or properly licensed sample data when reproducing demos.

## License

No license is declared yet. Ask the author before reusing or redistributing the code.
