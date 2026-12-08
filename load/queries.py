"""The 3 queries of the project (also used by the dashboard in M4).

Usage: python load/queries.py evolution <thème_id> | top [n] | volume
"""
import json
import sys

from load_mongo import get_collection

NO_ID = {"_id": 0}


def evolution(coll, theme_id):
    """R6: one theme week by week (served by the thème_id + semaine index)."""
    return list(coll.find({"thème_id": str(theme_id)}, NO_ID).sort("semaine", 1))


def _rate_stages():
    return [{"$addFields": {"taux_sans_resultat": {"$divide": ["$nb_sans_resultat", "$nb_recherches"]}}}]


def top_zero_rate(coll, n=5):
    """R1: themes with the highest zero-result rate over all weeks."""
    return list(coll.aggregate([
        {"$group": {"_id": "$thème_id", "libellé": {"$first": "$libellé"},
                    "nb_recherches": {"$sum": "$nb_recherches"}, "nb_sans_resultat": {"$sum": "$nb_sans_resultat"}}},
        *_rate_stages(),
        {"$sort": {"taux_sans_resultat": -1, "_id": 1}},
        {"$limit": n},
        {"$project": {"_id": 0, "thème_id": "$_id", "libellé": 1, "nb_recherches": 1,
                      "nb_sans_resultat": 1, "taux_sans_resultat": 1}},
    ]))


def volume_per_week(coll):
    """Search volume and zero-result rate per week, all themes together."""
    return list(coll.aggregate([
        {"$group": {"_id": "$semaine", "nb_recherches": {"$sum": "$nb_recherches"},
                    "nb_sans_resultat": {"$sum": "$nb_sans_resultat"}}},
        *_rate_stages(),
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "semaine": "$_id", "nb_recherches": 1, "nb_sans_resultat": 1,
                      "taux_sans_resultat": 1}},
    ]))


def main():
    coll = get_collection()
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "evolution" and len(sys.argv) == 3:
        rows = evolution(coll, sys.argv[2])
    elif cmd == "top":
        rows = top_zero_rate(coll, int(sys.argv[2]) if len(sys.argv) > 2 else 5)
    elif cmd == "volume":
        rows = volume_per_week(coll)
    else:
        sys.exit(__doc__)
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
