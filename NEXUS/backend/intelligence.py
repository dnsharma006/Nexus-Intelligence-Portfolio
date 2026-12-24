from __future__ import annotations

import hashlib
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Iterable

import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


TRAINING_EXAMPLES = {
    "customer_risk": [
        "analyze customer churn risk",
        "identify customers likely to leave",
        "which accounts have high retention risk",
        "show sentinel customer predictions",
        "summarize churn risk",
        "find customers at risk",
    ],
    "financial_risk": [
        "analyze loan default risk",
        "evaluate borrower credit risk",
        "show ldp portfolio exposure",
        "which loans may default",
        "analyze financial risk",
        "review borrower profiles",
    ],
    "knowledge": [
        "search the knowledge archive",
        "find a document passage",
        "retrieve saved reading notes",
        "search relocity",
        "understand this document",
        "show my research",
    ],
    "comparison": [
        "compare model responses",
        "compare multiple ai systems",
        "evaluate gpt claude and gemini",
        "which model gives the better answer",
        "run a multi model comparison",
    ],
    "workflow": [
        "create an intelligence workflow",
        "connect these systems",
        "build a cross application process",
        "route this task",
        "coordinate sentinel and relocity",
    ],
    "general": [
        "hello",
        "what can nexus do",
        "show the workspace",
        "help me",
        "summarize system status",
        "what integrations are available",
    ],
}


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


@dataclass
class Document:
    id: str
    title: str
    content: str
    source: str


class NexusNeuralRouter:
    def __init__(self) -> None:
        self.labels = list(TRAINING_EXAMPLES)
        self.label_to_index = {label: index for index, label in enumerate(self.labels)}
        self.word_map: dict[str, int] = {}
        self.features = 512
        self.model = torch.nn.Linear(self.features, len(self.labels))
        self._build_vocabulary()
        self._train()

    def _build_vocabulary(self) -> None:
        words = Counter()
        for examples in TRAINING_EXAMPLES.values():
            for example in examples:
                words.update(re.findall(r"[a-z0-9]+", normalize_text(example)))
        for word, _ in words.most_common(self.features):
            self.word_map[word] = len(self.word_map)

    def encode(self, text: str) -> torch.Tensor:
        vector = np.zeros(self.features, dtype=np.float32)
        normalized = normalize_text(text)
        for index, word in enumerate(re.findall(r"[a-z0-9]+", normalized)):
            known = self.word_map.get(word)
            if known is not None:
                vector[known] += 1.0
            else:
                digest = hashlib.blake2b(word.encode("utf-8"), digest_size=8).digest()
                feature_index = int.from_bytes(digest, "little") % self.features
                vector[feature_index] += 0.35
        norm = np.linalg.norm(vector)
        if norm:
            vector /= norm
        return torch.from_numpy(vector)

    def _train(self) -> None:
        texts: list[str] = []
        targets: list[int] = []
        for label, examples in TRAINING_EXAMPLES.items():
            for example in examples:
                texts.append(example)
                targets.append(self.label_to_index[label])

        matrix = torch.stack([self.encode(text) for text in texts])
        target_tensor = torch.tensor(targets, dtype=torch.long)
        optimizer = torch.optim.Adam(self.model.parameters(), lr=0.04)
        loss_function = torch.nn.CrossEntropyLoss()

        self.model.train()
        for _ in range(180):
            optimizer.zero_grad()
            loss = loss_function(self.model(matrix), target_tensor)
            loss.backward()
            optimizer.step()
        self.model.eval()

    def classify(self, text: str) -> dict[str, Any]:
        with torch.no_grad():
            logits = self.model(self.encode(text))
            probabilities = torch.softmax(logits, dim=0)
        ranked = sorted(
            (
                (label, float(probabilities[index]))
                for index, label in enumerate(self.labels)
            ),
            key=lambda item: item[1],
            reverse=True,
        )
        return {
            "intent": ranked[0][0],
            "confidence": round(ranked[0][1], 4),
            "scores": [
                {"intent": label, "confidence": round(confidence, 4)}
                for label, confidence in ranked
            ],
        }


class NexusIntelligence:
    def __init__(self) -> None:
        self.router = NexusNeuralRouter()
        self.documents: list[Document] = [
            Document(
                "nexus-architecture",
                "NEXUS architecture",
                "NEXUS connects SENTINEL, RELOCITY, LDP, external AI providers, and shared knowledge through adapters.",
                "nexus",
            ),
            Document(
                "nexus-trust",
                "NEXUS trust principles",
                "Predictions remain distinct from AI explanations. Users control context sharing and consequential actions require review.",
                "nexus",
            ),
        ]
        self.vectorizer: TfidfVectorizer | None = None
        self.document_matrix = None

    def add_documents(self, documents: Iterable[Document]) -> None:
        current_ids = {document.id for document in self.documents}
        for document in documents:
            if document.id not in current_ids:
                self.documents.append(document)
        self.vectorizer = None

    def retrieve(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        query = normalize_text(query)
        if not query:
            return []
        if self.vectorizer is None:
            corpus = [
                f"{document.title} {document.content}"
                for document in self.documents
            ]
            self.vectorizer = TfidfVectorizer(stop_words="english")
            self.document_matrix = self.vectorizer.fit_transform(corpus)
        query_matrix = self.vectorizer.transform([query])
        scores = cosine_similarity(query_matrix, self.document_matrix)[0]
        ranked_indexes = np.argsort(scores)[::-1][:limit]
        results = []
        for index in ranked_indexes:
            score = float(scores[index])
            if score <= 0:
                continue
            document = self.documents[int(index)]
            results.append({
                "id": document.id,
                "title": document.title,
                "source": document.source,
                "score": round(score, 4),
                "excerpt": document.content[:300],
            })
        return results

    def process(self, text: str, routes: dict[str, Any]) -> dict[str, Any]:
        route = self.router.classify(text)
        intent = route["intent"]
        evidence = self.retrieve(text, limit=3)

        selected_integration: str | None = None
        action = "status"
        payload: dict[str, Any] = {}

        if intent == "customer_risk":
            selected_integration = "sentinel"
            action = "dashboard"
        elif intent == "financial_risk":
            selected_integration = "ldp"
            action = "portfolio"
        elif intent in {"knowledge"}:
            selected_integration = "relocity"
            action = "archive.search"
            payload = {"query": text, "limit": 5}
        elif intent == "comparison":
            selected_integration = None
            action = "comparison"
        elif intent == "workflow":
            selected_integration = None
            action = "workflow"
        else:
            selected_integration = None
            action = "status"

        connected_result: dict[str, Any] | None = None
        if selected_integration:
            adapter = routes.get(selected_integration)
            if adapter is not None:
                try:
                    connected_result = adapter.execute(action, payload)
                except Exception as error:
                    connected_result = {"error": str(error), "available": False}

        if intent == "comparison":
            response = "NEXUS can coordinate multiple connected model providers, but no external provider is currently connected."
        elif intent == "workflow":
            response = "The task can be routed across SENTINEL, RELOCITY, and LDP. The proposed workflow should be reviewed before execution."
        elif intent == "general":
            response = "NEXUS is a local intelligence workspace for routing tasks across connected applications, shared knowledge, and AI providers."
        elif connected_result and "error" in connected_result:
            response = f"The {selected_integration.upper()} route was selected, but that integration could not complete the request."
        else:
            response = f"NEXUS routed this request to {selected_integration.upper()} using the native neural intent classifier."

        return {
            "query": text,
            "intent": route,
            "route": {
                "integration": selected_integration,
                "action": action,
            },
            "response": response,
            "evidence": evidence,
            "result": connected_result,
            "limitations": [
                "Intent routing is a local neural classifier and may be uncertain.",
                "Predictions from connected applications are separate from NEXUS-generated explanations.",
                "No external provider is assumed to have access unless explicitly connected.",
            ],
        }
