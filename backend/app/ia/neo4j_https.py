"""Client Neo4j via l'API HTTPS (Query API v2, port 443), sans Bolt."""
import base64
import json
import os
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class Neo4jError(RuntimeError):
    pass


def _unwrap(v):
    """Gère le JSON typé éventuel : {"$type": ..., "_value": ...}."""
    if isinstance(v, dict) and "$type" in v and "_value" in v:
        return _unwrap(v["_value"])
    if isinstance(v, list):
        return [_unwrap(x) for x in v]
    if isinstance(v, dict):
        return {k: _unwrap(x) for k, x in v.items()}
    return v


class Neo4jHTTPS:
    def __init__(self, uri, user, password, database="neo4j", timeout=25):
        host = urlparse(uri if "://" in uri else "https://" + uri).hostname
        if not host:
            raise ValueError("NEO4J_URI invalide")
        self.url = f"https://{host}:443/db/{database}/query/v2"
        token = base64.b64encode(f"{user}:{password}".encode()).decode()
        self.headers = {
            "Authorization": "Basic " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self.timeout = timeout

    @classmethod
    def from_env(cls):
        return cls(
            os.environ["NEO4J_URI"],
            os.getenv("NEO4J_USERNAME") or os.getenv("NEO4J_USER") or "neo4j",
            os.environ["NEO4J_PASSWORD"],
            os.getenv("NEO4J_DATABASE", "neo4j"),
        )

    def run(self, statement, parameters=None):
        body = json.dumps({"statement": statement, "parameters": parameters or {}}).encode()
        req = Request(self.url, data=body, headers=self.headers, method="POST")
        with urlopen(req, timeout=self.timeout) as r:
            payload = json.load(r)
        if payload.get("errors"):
            raise Neo4jError("Erreur Neo4j")
        data = _unwrap(payload.get("data", {}))
        fields = data.get("fields", [])
        return [dict(zip(fields, row)) for row in data.get("values", [])]
