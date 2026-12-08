"""Needs a running MongoDB (the VM). Uses its own throwaway database, never the real one."""
import pytest

pymongo = pytest.importorskip("pymongo")

from load_mongo import get_collection, load  # noqa: E402
from queries import evolution, top_zero_rate, volume_per_week  # noqa: E402

TEST_DB = "recherches_pedagogiques_pytest"
LABELS = {"1": "Algèbre", "2": "Calcul quantique", "3": "Probabilités"}
ROWS = [  # reducer output, as Hadoop writes it
    "1\t2026-W49\t3\t2\n",  # the professor's case: 0, 0, 2
    "1\t2026-W50\t10\t1\n",
    "2\t2026-W49\t4\t4\n",
    "2\t2026-W51\t6\t3\n",
]


@pytest.fixture
def coll():
    c = get_collection(TEST_DB)
    try:
        c.database.client.admin.command("ping")
    except pymongo.errors.PyMongoError:
        pytest.skip("MongoDB not reachable")
    c.drop()
    yield c
    c.database.client.drop_database(TEST_DB)


def test_one_document_per_theme_and_week(coll):
    assert load(coll, ROWS, LABELS) == 4
    assert coll.count_documents({}) == 4
    doc = coll.find_one({"thème_id": "1", "semaine": "2026-W49"}, {"_id": 0})
    assert doc == {"thème_id": "1", "libellé": "Algèbre", "semaine": "2026-W49",
                   "nb_recherches": 3, "nb_sans_resultat": 2, "taux_sans_resultat": 2 / 3}


def test_loading_twice_gives_the_same_documents(coll):
    load(coll, ROWS, LABELS)
    first = list(coll.find({}, {"_id": 0}).sort([("thème_id", 1), ("semaine", 1)]))
    load(coll, ROWS, LABELS)
    assert list(coll.find({}, {"_id": 0}).sort([("thème_id", 1), ("semaine", 1)])) == first


def test_index_theme_semaine_is_created_by_code(coll):
    load(coll, ROWS, LABELS)
    idx = coll.index_information()["theme_semaine"]
    assert idx["key"] == [("thème_id", 1), ("semaine", 1)]
    assert idx["unique"] is True


def test_evolution_is_sorted_by_week_and_uses_the_index(coll):
    load(coll, ROWS, LABELS)
    assert [d["semaine"] for d in evolution(coll, 2)] == ["2026-W49", "2026-W51"]
    plan = coll.find({"thème_id": "2"}).sort("semaine", 1).explain()
    assert "IXSCAN" in str(plan["queryPlanner"]["winningPlan"])


def test_top_zero_rate_orders_worst_theme_first(coll):
    load(coll, ROWS, LABELS)
    top = top_zero_rate(coll)
    assert [(t["thème_id"], t["nb_recherches"], t["nb_sans_resultat"]) for t in top] == [("2", 10, 7), ("1", 13, 3)]
    assert top[0]["libellé"] == "Calcul quantique"
    assert top[0]["taux_sans_resultat"] == 0.7


def test_volume_per_week(coll):
    load(coll, ROWS, LABELS)
    assert [(w["semaine"], w["nb_recherches"], w["nb_sans_resultat"]) for w in volume_per_week(coll)] == [
        ("2026-W49", 7, 6), ("2026-W50", 10, 1), ("2026-W51", 6, 3)]


def test_theme_missing_from_csv_is_refused(coll):
    with pytest.raises(ValueError, match="thème_id 9"):
        load(coll, ["9\t2026-W49\t1\t0\n"], LABELS)
    assert coll.count_documents({}) == 0


def test_empty_input_loads_nothing(coll):
    assert load(coll, [], LABELS) == 0
    assert coll.count_documents({}) == 0
