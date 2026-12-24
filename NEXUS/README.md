# NEXUS

Unified intelligence frontend and Dock backend.

## Run locally

Start Sentinel:

```powershell
Set-Location ..\Sentinel
python -m uvicorn app:app --host 127.0.0.1 --port 8001
```

Start NEXUS:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
python -m http.server 4173
```

Open `http://127.0.0.1:4173/`.
