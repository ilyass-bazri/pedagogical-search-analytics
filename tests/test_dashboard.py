"""API tests for the dashboard. Need a running MongoDB (the VM); throwaway database only."""
import pytest

pymongo = pytest.importorskip("pymongo")
pytest.importorskip("flask")

from app import create_app  # noqa: E402
from load_mongo import load  # noqa: E402
from test_mongo import LABELS, ROWS, coll  # noqa: E402,F401  (fixture reused)


def test_grille_returns_rate_and_volume(coll):  # noqa: F811
    load(coll, ROWS, LABELS)
    res = create_app(coll).test_client().get("/api/grille")
    assert res.status_code == 200
    first = res.get_json()[0]
    assert (first["libellé"], first["semaine"], first["nb_recherches"], first["nb_sans_resultat"]) == ("Algèbre", "2026-W49", 3, 2)
    assert first["taux_sans_resultat"] == pytest.approx(2 / 3)


def test_top_and_evolution_endpoints(coll):  # noqa: F811
    load(coll, ROWS, LABELS)
    client = create_app(coll).test_client()
    assert [t["thème_id"] for t in client.get("/api/top?n=1").get_json()] == ["2"]
    assert [d["semaine"] for d in client.get("/api/evolution/2").get_json()] == ["2026-W49", "2026-W51"]
    assert client.get("/api/evolution/999").get_json() == []


def test_volume_endpoint(coll):  # noqa: F811
    load(coll, ROWS, LABELS)
    weeks = create_app(coll).test_client().get("/api/volume").get_json()
    assert [(w["semaine"], w["nb_recherches"]) for w in weeks] == [("2026-W49", 7), ("2026-W50", 10), ("2026-W51", 6)]


def test_empty_database_gives_empty_lists(coll):  # noqa: F811
    client = create_app(coll).test_client()
    assert client.get("/api/grille").get_json() == []
    assert client.get("/api/top").get_json() == []


def test_mongo_down_gives_503_with_message():
    dead = pymongo.MongoClient("mongodb://127.0.0.1:1", serverSelectionTimeoutMS=200)["x"]["y"]
    res = create_app(dead).test_client().get("/api/grille")
    assert res.status_code == 503
    assert "MongoDB" in res.get_json()["erreur"]


def test_page_is_served(coll):  # noqa: F811
    res = create_app(coll).test_client().get("/")
    assert res.status_code == 200
    assert b"Recherches sans r" in res.data
    assert b"https://" not in res.data  # works offline: no CDN
    assert create_app(coll).test_client().get("/vendor/chart.umd.min.js").status_code == 200
