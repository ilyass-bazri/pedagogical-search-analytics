"""Load the reducer output into MongoDB: one document per theme and week.

Usage: python load/load_mongo.py <reducer_output.tsv> <themes.csv>
Env: MONGO_URI (default mongodb://localhost:27017), MONGO_DB (default recherches_pedagogiques)
"""
import csv
import os
import sys

from pymongo import ASCENDING, MongoClient, UpdateOne

COLLECTION = "stats_theme_semaine"


def get_collection(db_name=None):
    client = MongoClient(os.environ.get("MONGO_URI", "mongodb://localhost:27017"), serverSelectionTimeoutMS=3000)
    return client[db_name or os.environ.get("MONGO_DB", "recherches_pedagogiques")][COLLECTION]


def ensure_index(coll):
    # unique: also guarantees one document per theme and week
    coll.create_index([("thème_id", ASCENDING), ("semaine", ASCENDING)], unique=True, name="theme_semaine")


def load_labels(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {row["thème_id"]: row["libellé"] for row in csv.DictReader(f)}


def to_documents(lines, labels):
    for line in lines:
        theme, week, searches, zero = line.rstrip("\n").split("\t")
        if theme not in labels:
            raise ValueError(f"thème_id {theme} is not in themes.csv")
        searches, zero = int(searches), int(zero)
        yield {
            "thème_id": theme,
            "libellé": labels[theme],
            "semaine": week,
            "nb_recherches": searches,
            "nb_sans_resultat": zero,
            "taux_sans_resultat": zero / searches,
        }


def load(coll, lines, labels):
    """Upsert on (thème_id, semaine): loading the same file again gives the same documents."""
    ensure_index(coll)
    ops = [UpdateOne({"thème_id": d["thème_id"], "semaine": d["semaine"]}, {"$set": d}, upsert=True)
           for d in to_documents(lines, labels)]
    if not ops:
        return 0
    coll.bulk_write(ops, ordered=False)
    return len(ops)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    coll = get_collection()
    with open(sys.argv[1], encoding="utf-8") as f:
        n = load(coll, f, load_labels(sys.argv[2]))
    print(f"upserted {n} rows; {coll.count_documents({})} documents in {coll.database.name}.{coll.name}")


if __name__ == "__main__":
    main()
