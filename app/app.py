"""ConsumeSafe: check a product for boycott status and find a Tunisian alternative."""

from __future__ import annotations

import json
import os
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = BASE_DIR / "data" / "products.json"
MAX_QUERY_LENGTH = 80
MAX_RESULTS = 6

STOP_WORDS = {
    "a",
    "an",
    "and",
    "de",
    "des",
    "du",
    "et",
    "la",
    "le",
    "les",
    "of",
    "the",
}

CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
        "object-src 'none'",
        "img-src 'self' data:",
        "font-src 'self' https://fonts.gstatic.com",
        "style-src 'self' https://fonts.googleapis.com",
        "script-src 'self'",
        "connect-src 'self'",
    ]
)


def normalize_text(value: str) -> str:
    """Lowercase, remove accents, and keep only letters and numbers."""
    decomposed = unicodedata.normalize("NFKD", value or "")
    without_accents = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    cleaned = "".join(
        character if character.isalnum() else " " for character in without_accents.casefold()
    )
    return " ".join(cleaned.split())


def load_catalog_from_mapping(catalog: dict[str, Any]) -> dict[str, Any]:
    """Validate a catalog already loaded as a mapping."""
    if not isinstance(catalog, dict) or not isinstance(catalog.get("products"), list):
        raise ValueError("Catalog must contain a 'products' list.")

    seen_ids: set[str] = set()
    for product in catalog["products"]:
        if not isinstance(product, dict):
            raise ValueError("Each product must be an object.")
        product_id = product.get("id")
        if not product_id or product_id in seen_ids:
            raise ValueError(f"Product id is missing or duplicated: {product_id!r}")
        seen_ids.add(product_id)
        if product.get("status") not in {"boycotted", "safe"}:
            raise ValueError(f"Unsupported status for product {product_id!r}")
        if not product.get("name") or not product.get("brand"):
            raise ValueError(f"Product {product_id!r} needs a name and a brand.")

    catalog.setdefault("metadata", {})
    return catalog


def load_catalog(path: Path) -> dict[str, Any]:
    """Read and validate the local JSON catalog."""
    with path.open("r", encoding="utf-8") as catalog_file:
        catalog = json.load(catalog_file)
    return load_catalog_from_mapping(catalog)


def public_view(product: dict[str, Any]) -> dict[str, Any]:
    """Return the safe, public fields for a product."""
    is_boycotted = product["status"] == "boycotted"
    return {
        "id": product["id"],
        "name": product["name"],
        "brand": product["brand"],
        "category": product.get("category", "Other"),
        "status": product["status"],
        "is_boycotted": is_boycotted,
        "reason": product.get("reason") if is_boycotted else None,
        "note": product.get("note") if not is_boycotted else None,
        "alternative": product.get("alternative") if is_boycotted else None,
    }


def _match_score(product: dict[str, Any], query_norm: str, query_tokens: set[str]) -> tuple[float, str]:
    primary_haystacks = [normalize_text(product["name"]), normalize_text(product["brand"])]
    primary_haystacks.extend(
        normalize_text(alias) for alias in product.get("aliases", [])
    )
    related_haystacks = [normalize_text(product.get("category", ""))]
    alternative = product.get("alternative")
    if alternative:
        related_haystacks.extend(
            normalize_text(alternative.get(field, ""))
            for field in ("name", "brand")
        )

    if any(query_norm == haystack for haystack in primary_haystacks):
        return 1.0, "exact"
    if any(query_norm == haystack for haystack in related_haystacks):
        return 0.75, "related"

    def token_recall(haystacks: list[str]) -> float:
        catalog_tokens = {
            token for haystack in haystacks for token in haystack.split()
        }
        matched_tokens = {
            query_token
            for query_token in query_tokens
            if query_token in catalog_tokens
            or (
                len(query_token) >= 1
                and any(token.startswith(query_token) for token in catalog_tokens)
            )
        }
        return len(matched_tokens) / len(query_tokens)

    recall = token_recall(primary_haystacks)
    if recall >= 0.5:
        prefix_match = any(
            haystack.startswith(query_norm) for haystack in primary_haystacks
        )
        score = 0.5 + (0.4 * recall) + (0.1 if prefix_match else 0.0)
        return score, "prefix" if prefix_match else "partial"

    recall = token_recall(related_haystacks)
    if recall < 0.5:
        return 0.0, "none"

    prefix_match = any(
        haystack.startswith(query_norm) for haystack in related_haystacks
    )
    score = 0.3 + (0.3 * recall) + (0.1 if prefix_match else 0.0)
    return score, "related"


def search_products(catalog: dict[str, Any], raw_query: str) -> list[dict[str, Any]]:
    """Rank matching products. Exact phrase, then prefix, then token matches."""
    query = (raw_query or "").strip()
    query_norm = normalize_text(query)
    query_tokens = {token for token in query_norm.split() if token not in STOP_WORDS}
    if not query_norm or not query_tokens:
        return []

    ranked: list[tuple[float, int, str, dict[str, Any], str]] = []
    for product in catalog["products"]:
        score, match_type = _match_score(product, query_norm, query_tokens)
        if score <= 0:
            continue
        # Boycotted matches come first when two products rank the same.
        boycott_rank = 0 if product["status"] == "boycotted" else 1
        ranked.append((score, boycott_rank, product["name"].casefold(), product, match_type))

    ranked.sort(key=lambda item: (-item[0], item[1], item[2]))
    results: list[dict[str, Any]] = []
    for _, _, _, product, match_type in ranked[:MAX_RESULTS]:
        item = public_view(product)
        item["match"] = match_type
        results.append(item)
    return results


def create_app(data_path: str | os.PathLike[str] | None = None) -> Flask:
    """Application factory. Pass a data path to use another catalog, for example in tests."""
    app = Flask(__name__, static_folder="static", static_url_path="/asset")
    catalog_path = Path(data_path) if data_path else Path(
        os.environ.get("CONSUMESAFE_DATA_PATH", str(DEFAULT_DATA_PATH))
    )
    state = {"checks_run": 0}
    catalog_holder: dict[str, dict[str, Any] | None] = {"catalog": None}
    if data_path is not None or catalog_path.exists():
        catalog_holder["catalog"] = load_catalog(catalog_path)
    app.extensions["consumesafe"] = {"catalog_holder": catalog_holder, "state": state}

    def ensure_catalog() -> dict[str, Any]:
        catalog = catalog_holder["catalog"]
        if catalog is not None:
            return catalog

        try:
            workers_env = request.environ.get("workers.env")
            assets = workers_env.ASSETS if workers_env is not None else None
            if assets is not None:
                from pyodide.ffi import run_sync

                asset_response = run_sync(
                    assets.fetch("https://assets.local/data/products.json")
                )
                if not asset_response.ok:
                    raise RuntimeError(
                        f"Could not load catalog asset: HTTP {asset_response.status}"
                    )
                catalog_text = run_sync(asset_response.text())
                catalog = load_catalog_from_mapping(json.loads(catalog_text))
            else:
                catalog = load_catalog(catalog_path)
        except (AttributeError, ImportError, RuntimeError):
            catalog = load_catalog(catalog_path)

        catalog_holder["catalog"] = catalog
        return catalog

    def fetch_worker_asset(filename: str) -> Response | None:
        try:
            workers_env = request.environ.get("workers.env")
            assets = workers_env.ASSETS if workers_env is not None else None
            if assets is None:
                return None

            from pyodide.ffi import run_sync

            asset_response = run_sync(
                assets.fetch(f"https://assets.local/{filename}")
            )
            if not asset_response.ok:
                return None

            content_type = asset_response.headers.get(
                "content-type",
                "application/octet-stream",
            )
            if content_type.startswith("text/") or "javascript" in content_type or "svg" in content_type:
                content = run_sync(asset_response.text())
            else:
                content = run_sync(asset_response.bytes())
            return Response(
                content,
                status=asset_response.status,
                content_type=content_type,
            )
        except (AttributeError, ImportError, RuntimeError):
            return None

    def perform_search(raw_query: str) -> dict[str, Any]:
        catalog = ensure_catalog()
        query = (raw_query or "").strip()[:MAX_QUERY_LENGTH]
        results = search_products(catalog, query)
        if query:
            state["checks_run"] += 1
        return {
            "query": query,
            "count": len(results),
            "boycott_count": sum(1 for item in results if item["is_boycotted"]),
            "results": results,
            "disclaimer": catalog.get("metadata", {}).get("disclaimer", ""),
            "catalog_updated": catalog.get("metadata", {}).get("updated", ""),
            "catalog_version": catalog.get("metadata", {}).get("version", ""),
        }

    def stats_snapshot() -> dict[str, int]:
        catalog = ensure_catalog()
        checks_run = state["checks_run"]
        return {
            "products_indexed": len(catalog["products"]),
            "alternatives_mapped": sum(
                1
                for product in catalog["products"]
                if product.get("alternative")
            ),
            "verified_sources": sum(
                1
                for source in catalog.get("metadata", {}).get("sources", [])
                if source.get("url")
            ),
            "checks_run": checks_run,
        }

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), geolocation=(), microphone=()"
        )
        response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        return response

    @app.get("/")
    def index():
        raw_query = (request.args.get("q") or "").strip()[:MAX_QUERY_LENGTH]
        initial_result = perform_search(raw_query) if raw_query else None
        return render_template(
            "index.html",
            initial_query=raw_query,
            initial_result=initial_result,
            stats=stats_snapshot(),
            current_year=datetime.now(timezone.utc).year,
        )

    @app.get("/api/search")
    def api_search():
        raw_query = request.args.get("q", "")
        if len(raw_query.strip()) > MAX_QUERY_LENGTH:
            return (
                jsonify(
                    {
                        "error": "query_too_long",
                        "message": f"Keep the search to {MAX_QUERY_LENGTH} characters or fewer.",
                    }
                ),
                400,
            )
        return jsonify(perform_search(raw_query))

    @app.get("/api/suggestions")
    def api_suggestions():
        catalog = ensure_catalog()
        raw_query = request.args.get("q", "")
        if len(raw_query.strip()) > MAX_QUERY_LENGTH:
            return (
                jsonify(
                    {
                        "error": "query_too_long",
                        "message": f"Keep the search to {MAX_QUERY_LENGTH} characters or fewer.",
                    }
                ),
                400,
            )
        recommendations = search_products(
            catalog, raw_query.strip()[:MAX_QUERY_LENGTH]
        )
        return jsonify(
            {
                "query": raw_query.strip()[:MAX_QUERY_LENGTH],
                "recommendations": [
                    {
                        "id": product["id"],
                        "name": product["name"],
                        "brand": product["brand"],
                        "category": product["category"],
                        "is_boycotted": product["is_boycotted"],
                    }
                    for product in recommendations
                ],
            }
        )

    @app.get("/health")
    def health():
        catalog = ensure_catalog()
        return jsonify(
            {
                "status": "ok",
                "service": "consumesafe",
                "catalog_loaded": True,
                "products": len(catalog["products"]),
                "checks_run": stats_snapshot()["checks_run"],
            }
        )

    @app.get("/asset/styles.css")
    def worker_stylesheet():
        asset = fetch_worker_asset("styles.css")
        if asset is not None:
            return asset
        return "Stylesheet not found.", 404

    @app.get("/asset/js/<path:filename>")
    def worker_javascript(filename: str):
        asset = fetch_worker_asset(f"js/{filename}")
        if asset is not None:
            return asset
        return "JavaScript not found.", 404

    @app.get("/asset/img/<path:filename>")
    def worker_image(filename: str):
        asset = fetch_worker_asset(f"img/{filename}")
        if asset is not None:
            return asset
        return "Image not found.", 404

    @app.get("/asset/<path:filename>")
    def worker_static_asset(filename: str):
        asset = fetch_worker_asset(filename)
        if asset is not None:
            return asset
        return "Asset not found.", 404

    @app.get("/metrics")
    def metrics():
        stats = stats_snapshot()
        body = "\n".join(
            [
                "# HELP consumesafe_products_indexed Number of products in the catalog.",
                "# TYPE consumesafe_products_indexed gauge",
                f"consumesafe_products_indexed {stats['products_indexed']}",
                "# HELP consumesafe_alternatives_mapped Number of products with a local alternative.",
                "# TYPE consumesafe_alternatives_mapped gauge",
                f"consumesafe_alternatives_mapped {stats['alternatives_mapped']}",
                "# HELP consumesafe_verified_sources Number of catalog sources with a URL.",
                "# TYPE consumesafe_verified_sources gauge",
                f"consumesafe_verified_sources {stats['verified_sources']}",
                "# HELP consumesafe_checks_total Product searches served by this process.",
                "# TYPE consumesafe_checks_total counter",
                f"consumesafe_checks_total {stats['checks_run']}",
                "",
            ]
        )
        return Response(body, mimetype="text/plain; version=0.0.4; charset=utf-8")

    @app.get("/<path:filename>")
    def worker_asset(filename: str):
        asset = fetch_worker_asset(filename)
        if asset is not None:
            return asset
        if request.path.startswith("/api/"):
            return jsonify(
                {"error": "not_found", "message": "Endpoint not found."}
            ), 404
        return "Page not found.", 404

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "not_found", "message": "Endpoint not found."}), 404
        return "Page not found.", 404

    @app.errorhandler(500)
    def server_error(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "server_error", "message": "Unexpected server error."}), 500
        return "Unexpected server error.", 500

    return app


app = create_app()

try:
    from workers import wsgi

    Default = wsgi.entrypoint(app)
except ImportError:
    Default = None


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8080")), debug=False)
