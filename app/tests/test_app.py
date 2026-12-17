"""Unit tests for the ConsumeSafe Flask application."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from app import create_app, normalize_text, search_products  # noqa: E402

DATA_FILE = APP_DIR / "data" / "products.json"


@pytest.fixture()
def catalog() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@pytest.fixture()
def app():
    application = create_app(DATA_FILE)
    application.config.update(TESTING=True)
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


def test_catalog_has_realistic_boycott_and_local_entries(catalog):
    products = catalog["products"]
    boycotted = [p for p in products if p["status"] == "boycotted"]
    safe = [p for p in products if p["status"] == "safe"]

    assert len(products) >= 20
    assert len(boycotted) >= 15
    assert len(safe) >= 6
    assert len({p["id"] for p in products}) == len(products)

    for product in boycotted:
        assert product["reason"].strip()
        assert product["alternative"]["name"].strip()
        assert product["alternative"]["description"].strip()
    for product in safe:
        assert product["note"].strip()
        assert "alternative" not in product


def test_normalize_text_removes_accents_case_and_punctuation():
    assert normalize_text("  Café  Bondin!! ") == "cafe bondin"
    assert normalize_text("Coca-Cola Zéro") == "coca cola zero"
    assert normalize_text("Nescafé") == "nescafe"


def test_search_boycotted_product_returns_alternative(catalog):
    results = search_products(catalog, "coca-cola")
    assert results
    first = results[0]
    assert first["name"] == "Coca-Cola"
    assert first["is_boycotted"] is True
    assert first["reason"]
    assert first["alternative"]["name"] == "Boga Cola"


def test_search_handles_accents_and_case(catalog):
    results = search_products(catalog, "NESCAFÉ")
    assert results
    assert results[0]["name"] == "Nescafé Classic"
    assert results[0]["alternative"]["name"] == "Café Bondin"

    cafe_results = search_products(catalog, "cafe")
    assert any(item["name"] == "Café Bondin" for item in cafe_results)


def test_search_safe_local_product(catalog):
    results = search_products(catalog, "Boga")
    assert results
    first = results[0]
    assert first["name"] == "Boga Cola"
    assert first["is_boycotted"] is False
    assert first["alternative"] is None
    assert first["reason"] is None
    assert first["note"]


def test_search_ranks_boycotted_match_first(catalog):
    results = search_products(catalog, "cola")
    names = [item["name"] for item in results]
    assert names[0] == "Coca-Cola"
    assert "Boga Cola" in names


def test_search_has_no_false_match_for_unknown_product(catalog):
    assert search_products(catalog, "zzzz-not-a-product") == []


def test_search_ignores_punctuation_only_queries(catalog):
    assert search_products(catalog, "!!!???") == []


def test_search_recommends_products_by_category(catalog):
    results = search_products(catalog, "coffee")
    names = {item["name"] for item in results}
    assert "Nescafé Classic" in names
    assert "Café Bondin" in names


def test_search_recommends_product_for_short_prefix(catalog):
    results = search_products(catalog, "b")
    assert "Boga Cola" in {item["name"] for item in results}


def test_api_suggestions_returns_product_recommendations(client):
    response = client.get("/api/suggestions?q=coffee")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["query"] == "coffee"
    names = {item["name"] for item in payload["recommendations"]}
    assert "Nescafé Classic" in names
    assert "Café Bondin" in names


def test_api_suggestions_includes_boga_for_single_letter_prefix(client):
    response = client.get("/api/suggestions?q=b")
    assert response.status_code == 200
    names = {item["name"] for item in response.get_json()["recommendations"]}
    assert "Boga Cola" in names


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["catalog_loaded"] is True
    assert payload["products"] >= 20


def test_metrics_endpoint_exposes_catalog_and_search_metrics(client):
    client.get("/api/search?q=boga")

    response = client.get("/metrics")
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert response.mimetype == "text/plain"
    assert "consumesafe_products_indexed " in body
    assert "consumesafe_alternatives_mapped " in body
    assert "consumesafe_checks_total 1" in body


def test_api_search_boycotted_payload(client):
    response = client.get("/api/search?q=carrefour")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["query"] == "carrefour"
    assert payload["count"] >= 1
    assert payload["boycott_count"] >= 1
    first = payload["results"][0]
    assert first["name"] == "Carrefour"
    assert first["is_boycotted"] is True
    assert first["alternative"]["name"] == "Aziza"
    assert "disclaimer" in payload


def test_api_search_safe_payload(client):
    response = client.get("/api/search?q=safia")
    assert response.status_code == 200
    first = response.get_json()["results"][0]
    assert first["name"] == "Safia Mineral Water"
    assert first["is_boycotted"] is False
    assert first["note"]


def test_api_search_empty_query_returns_empty_results(client):
    response = client.get("/api/search")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["count"] == 0
    assert payload["results"] == []


def test_api_search_rejects_overlong_query(client):
    response = client.get("/api/search?q=" + "a" * 100)
    assert response.status_code == 400
    assert response.get_json()["error"] == "query_too_long"


def test_index_renders_landing_page_without_query(client):
    response = client.get("/")
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Know what you buy. Choose local." in body
    header = body.split("</header>", 1)[0]
    assert (
        '<span class="wordmark__text">Consume'
        '<span class="realistic-marker-highlight">Safe</span></span>'
    ) in header
    assert "wordmark__mark" not in header
    assert 'id="marker-shape"' in body
    footer = body.split("<footer", 1)[1]
    assert (
        '<span class="wordmark__text">Consume'
        '<span class="realistic-marker-highlight">Safe</span></span>'
    ) in footer
    assert "wordmark__mark" not in footer
    for section_id in [
        'id="about"',
        'id="impact"',
        'id="gallery"',
        'id="team"',
        'id="updates"',
        'id="closing"',
        'id="search"',
    ]:
        assert section_id in body
    assert "Host+Grotesk" in body
    assert "hidden" in body
    assert "Raed Affes" in body
    assert "Rabie Ben Letaif" in body
    assert body.count(">The team<") == 1
    assert "ENSI Student" not in body
    assert "Local SVG illustration" not in body


def test_index_server_side_fallback_renders_results(client):
    response = client.get("/?q=carrefour")
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Results for" in body
    assert "Carrefour" in body
    assert "Boycotted" in body
    assert "Aziza" in body
    assert 'value="carrefour"' in body


def test_index_server_side_fallback_handles_no_results(client):
    response = client.get("/?q=zzzz")
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "No match in the local catalog" in body


def test_checks_run_increments_after_search(client, app):
    state = app.extensions["consumesafe"]["state"]
    assert state["checks_run"] == 0
    client.get("/api/search?q=boga")
    client.get("/api/search?q=pepsi")
    client.get("/api/search?q=pepsi")
    assert state["checks_run"] == 3

    client.get("/")  # No query, so no extra check.
    assert state["checks_run"] == 3


def test_security_headers_are_set(client):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert "fonts.googleapis.com" in response.headers["Content-Security-Policy"]


def test_unknown_api_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"


def test_invalid_catalog_is_rejected(tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text(json.dumps({"products": [{"id": "x", "name": "X"}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        create_app(bad_file)
