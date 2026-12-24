from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


PORTFOLIO_ROOT = Path(__file__).resolve().parents[2]
RELOCITY_ROOT = PORTFOLIO_ROOT / "Relocity"
if str(RELOCITY_ROOT) not in sys.path:
    sys.path.insert(0, str(RELOCITY_ROOT))

from ReloArchive import ReloArchive
try:
    from .intelligence import Document, NexusIntelligence
except ImportError:
    from intelligence import Document, NexusIntelligence


class ExecuteRequest(BaseModel):
    action: str = "status"
    payload: dict[str, Any] = {}


app = FastAPI(title="NEXUS Dock", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

nexus_intelligence = NexusIntelligence()


def refresh_relocity_documents() -> None:
    relocity = adapters["relocity"]
    if not isinstance(relocity, RelocityAdapter):
        return
    documents = [
        Document(
            f"relocity-{item.id}",
            item.title,
            item.content,
            "relocity",
        )
        for item in relocity.archive.list_items(limit=1000)
    ]
    nexus_intelligence.add_documents(documents)


def http_json(url: str, timeout: float = 1.5) -> dict[str, Any]:
    with urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


class BaseAdapter:
    integration_id: str
    name: str
    kind: str
    capabilities: list[str]

    def connect(self) -> dict[str, Any]:
        raise NotImplementedError

    def disconnect(self) -> dict[str, Any]:
        return {"status": "disconnected", "connected": False}

    def health_check(self) -> dict[str, Any]:
        raise NotImplementedError

    def get_metadata(self) -> dict[str, Any]:
        return {
            "id": self.integration_id,
            "name": self.name,
            "kind": self.kind,
            "capabilities": self.capabilities,
        }

    def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


class SentinelAdapter(BaseAdapter):
    integration_id = "sentinel"
    name = "SENTINEL"
    kind = "application"
    capabilities = ["dashboard", "customers", "predict", "models"]

    def __init__(self) -> None:
        self.base_url = "http://127.0.0.1:8001"

    def connect(self) -> dict[str, Any]:
        return self.health_check()

    def health_check(self) -> dict[str, Any]:
        try:
            result = http_json(f"{self.base_url}/api/health")
            return {
                "status": "connected",
                "connected": True,
                "healthy": True,
                "detail": "SENTINEL API reachable",
                "base_url": self.base_url,
                "metadata": result,
            }
        except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
            return {
                "status": "offline",
                "connected": False,
                "healthy": False,
                "detail": "SENTINEL API is not running at port 8001",
                "base_url": self.base_url,
            }

    def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        routes = {
            "dashboard": "/api/dashboard",
            "customers": "/api/customers",
            "models": "/api/models",
        }
        if action == "predict":
            url = f"{self.base_url}/api/predict"
            import urllib.request

            request = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                return json.loads(response.read().decode("utf-8"))
        if action not in routes:
            raise HTTPException(status_code=400, detail=f"Unknown SENTINEL action: {action}")

        params = "&".join(
            f"{key}={value}"
            for key, value in payload.items()
            if value is not None
        )
        url = f"{self.base_url}{routes[action]}"
        if params:
            url = f"{url}?{params}"
        try:
            return http_json(url, timeout=5)
        except (URLError, HTTPError, TimeoutError):
            raise HTTPException(status_code=503, detail="SENTINEL API is unavailable")


class RelocityAdapter(BaseAdapter):
    integration_id = "relocity"
    name = "RELOCITY"
    kind = "application"
    capabilities = ["archive.list", "archive.search", "archive.add"]

    def __init__(self) -> None:
        self.archive = ReloArchive(RELOCITY_ROOT)

    def connect(self) -> dict[str, Any]:
        return self.health_check()

    def health_check(self) -> dict[str, Any]:
        try:
            collections = self.archive.list_collections()
            items = self.archive.list_items(limit=1000)
            return {
                "status": "connected",
                "connected": True,
                "healthy": True,
                "detail": "RELOCITY archive available",
                "collections": len(collections),
                "items": len(items),
            }
        except Exception as error:
            return {
                "status": "offline",
                "connected": False,
                "healthy": False,
                "detail": str(error),
            }

    def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        if action == "archive.list":
            collection = payload.get("collection")
            limit = min(int(payload.get("limit", 100)), 1000)
            items = self.archive.list_items(collection=collection, limit=limit)
            return {"items": [item.__dict__ for item in items], "count": len(items)}
        if action == "archive.search":
            query = str(payload.get("query", "")).strip()
            limit = min(int(payload.get("limit", 100)), 1000)
            items = self.archive.search(query, limit=limit)
            return {"items": [item.__dict__ for item in items], "count": len(items)}
        if action == "archive.add":
            title = str(payload.get("title", "Untitled"))
            content = str(payload.get("content", "")).strip()
            if not content:
                raise HTTPException(status_code=400, detail="Archive content is required")
            item_id = self.archive.add_item(
                title,
                content,
                str(payload.get("item_type", "note")),
                str(payload.get("collection", "Reading notes")),
                str(payload.get("tags", "")),
            )
            return {"id": item_id, "created": True}
        raise HTTPException(status_code=400, detail=f"Unknown RELOCITY action: {action}")


class LDPAdapter(BaseAdapter):
    integration_id = "ldp"
    name = "LDP"
    kind = "application"
    capabilities = ["borrowers", "predict", "portfolio", "models"]

    borrowers = [
        {"id": "BRW-1042", "segment": "Salaried · 5+ years", "amount": 24800, "probability": 0.018, "risk": "low"},
        {"id": "BRW-0871", "segment": "Self-employed · 3 years", "amount": 12600, "probability": 0.032, "risk": "low"},
        {"id": "BRW-1196", "segment": "Salaried · 2 years", "amount": 31900, "probability": 0.087, "risk": "moderate"},
        {"id": "BRW-0634", "segment": "Small business · 6 years", "amount": 18400, "probability": 0.054, "risk": "moderate"},
        {"id": "BRW-0928", "segment": "Contractor · 4 years", "amount": 9700, "probability": 0.121, "risk": "high"},
        {"id": "BRW-1405", "segment": "Salaried · 8+ years", "amount": 45200, "probability": 0.024, "risk": "low"},
        {"id": "BRW-0783", "segment": "Small business · 2 years", "amount": 22100, "probability": 0.096, "risk": "moderate"},
        {"id": "BRW-1129", "segment": "Self-employed · 1 year", "amount": 11500, "probability": 0.183, "risk": "high"},
    ]

    def connect(self) -> dict[str, Any]:
        return self.health_check()

    def health_check(self) -> dict[str, Any]:
        return {
            "status": "connected",
            "connected": True,
            "healthy": True,
            "detail": "LDP demo intelligence available",
            "demo": True,
        }

    def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        if action == "borrowers":
            search = str(payload.get("search", "")).strip().lower()
            risk = str(payload.get("risk", "all")).lower()
            rows = [
                row for row in self.borrowers
                if (risk == "all" or row["risk"] == risk)
                and (not search or search in f"{row['id']} {row['segment']}".lower())
            ]
            return {"borrowers": rows, "count": len(rows), "demo": True}
        if action == "portfolio":
            high = sum(row["risk"] == "high" for row in self.borrowers)
            moderate = sum(row["risk"] == "moderate" for row in self.borrowers)
            low = sum(row["risk"] == "low" for row in self.borrowers)
            exposure = sum(row["amount"] for row in self.borrowers)
            return {
                "demo": True,
                "kpis": {
                    "borrowers": len(self.borrowers),
                    "portfolioExposure": exposure,
                    "highRisk": high,
                    "moderateRisk": moderate,
                    "lowRisk": low,
                },
            }
        if action == "predict":
            probability = max(0.0, min(1.0, float(payload.get("probability", 0.05))))
            risk = "high" if probability >= 0.12 else "moderate" if probability >= 0.05 else "low"
            return {
                "demo": True,
                "probability": probability,
                "risk": risk,
                "notice": "LDP is currently using demonstration data, not a validated lending model.",
            }
        if action == "models":
            return {
                "demo": True,
                "models": [{"name": "LDP demo risk bands", "status": "not validated", "notice": "Replace with the production model API"}],
            }
        raise HTTPException(status_code=400, detail=f"Unknown LDP action: {action}")


class ProviderAdapter(BaseAdapter):
    kind = "provider"

    def __init__(self, integration_id: str, name: str, connected: bool = False) -> None:
        self.integration_id = integration_id
        self.name = name
        self.capabilities = ["chat", "models"]
        self._connected = connected

    def connect(self) -> dict[str, Any]:
        self._connected = True
        return self.health_check()

    def disconnect(self) -> dict[str, Any]:
        self._connected = False
        return {"status": "disconnected", "connected": False}

    def health_check(self) -> dict[str, Any]:
        return {
            "status": "connected" if self._connected else "available",
            "connected": self._connected,
            "healthy": self._connected,
            "detail": "Configured provider" if self._connected else "API credentials required",
        }

    def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self._connected:
            raise HTTPException(status_code=409, detail=f"{self.name} is not connected")
        raise HTTPException(status_code=501, detail=f"{self.name} provider execution is not configured")


adapters: dict[str, BaseAdapter] = {
    "sentinel": SentinelAdapter(),
    "relocity": RelocityAdapter(),
    "ldp": LDPAdapter(),
    "openai": ProviderAdapter("openai", "OpenAI", False),
    "anthropic": ProviderAdapter("anthropic", "Anthropic", False),
    "gemini": ProviderAdapter("gemini", "Google Gemini", False),
    "ollama": ProviderAdapter("ollama", "Ollama", False),
}

refresh_relocity_documents()


class IntelligenceRequest(BaseModel):
    query: str


@app.get("/api/intelligence/status")
def intelligence_status() -> dict[str, Any]:
    return {
        "status": "ready",
        "name": "NEXUS Native Intelligence",
        "type": "neural intent routing + retrieval",
        "provider": "local",
        "model": "PyTorch linear neural intent classifier",
        "intents": nexus_intelligence.router.labels,
        "documentCount": len(nexus_intelligence.documents),
    }


@app.post("/api/intelligence/process")
def process_intelligence(request: IntelligenceRequest) -> dict[str, Any]:
    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="A query is required")
    return nexus_intelligence.process(query, adapters)


@app.post("/api/intelligence/retrieve")
def retrieve_intelligence(request: IntelligenceRequest) -> dict[str, Any]:
    return {
        "query": request.query,
        "results": nexus_intelligence.retrieve(request.query),
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "NEXUS"}


@app.get("/api/dock")
def dock_registry() -> dict[str, Any]:
    integrations = []
    for adapter in adapters.values():
        metadata = adapter.get_metadata()
        integrations.append({**metadata, **adapter.health_check()})
    return {"integrations": integrations, "count": len(integrations)}


@app.post("/api/dock/{integration_id}/connect")
def connect_integration(integration_id: str) -> dict[str, Any]:
    adapter = adapters.get(integration_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail="Integration not found")
    return {**adapter.get_metadata(), **adapter.connect()}


@app.post("/api/dock/{integration_id}/disconnect")
def disconnect_integration(integration_id: str) -> dict[str, Any]:
    adapter = adapters.get(integration_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail="Integration not found")
    return {**adapter.get_metadata(), **adapter.disconnect()}


@app.post("/api/dock/{integration_id}/execute")
def execute_integration(integration_id: str, request: ExecuteRequest) -> dict[str, Any]:
    adapter = adapters.get(integration_id)
    if adapter is None:
        raise HTTPException(status_code=404, detail="Integration not found")
    return adapter.execute(request.action, request.payload)
