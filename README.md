# Analyse des recherches pédagogiques sans résultat (Hadoop + MongoDB)

Quels thèmes sont difficiles à trouver sur une plateforme de ressources pédagogiques ? Pour chaque thème et chaque semaine, ce projet compte le nombre de recherches et le nombre de recherches **sans résultat**, puis affiche le taux sans résultat et le volume sur un petit tableau de bord.

**Projet académique** Big Data (ISMAGI), réalisé seul. Stack : Hadoop Streaming 3.5.0 (mapper / reducer en Python) → MongoDB 8.0 → tableau de bord Flask + Chart.js, sur un cluster Hadoop à un nœud dans une VM VirtualBox (Ubuntu 24.04).

![Tableau de bord](docs/captures/dashboard_desktop.png)

## Les données sont fictives
- Toutes les recherches sont **générées** par `data/generate.py` (avec une graine : la même graine donne toujours le même fichier). Aucune donnée réelle d'utilisateur.
- Les thèmes « difficiles » sont **placés exprès par le générateur** : *Langue amazighe* (62 %), *Calcul quantique* (55 %), *Statistiques bayésiennes* (40 %). Si le tableau de bord les met en tête, cela prouve que la chaîne les retrouve, pas un fait réel.
- Environ 0,1 % des lignes sont volontairement cassées (JSON invalide, champ manquant, thème inconnu, nombre négatif) pour montrer que les lignes invalides sont **comptées**, jamais ignorées en silence.

## Chaîne de traitement
![Architecture](docs/captures/architecture.png)

```mermaid
flowchart LR
  G[generate.py] --> J[searches.jsonl] & C[themes.csv]
  J --> H[(HDFS)]
  H --> M[mapper.py<br/>validation, semaine ISO]
  C -. -files .-> M
  M --> R[reducer.py<br/>somme par thème + semaine]
  R --> O[part-00000]
  O --> L[load_mongo.py<br/>upsert + index]
  L --> DB[(MongoDB<br/>stats_theme_semaine)]
  DB --> A[API Flask] --> D[Tableau de bord]
```

- **Semaine** = semaine ISO, du lundi au dimanche, écrite `2026-W49`.
- **Document** (un par thème et par semaine) : `thème_id, libellé, semaine, nb_recherches, nb_sans_resultat, taux_sans_resultat`.
- **Index** unique sur `thème_id` + `semaine`, créé par `load/load_mongo.py`. La requête d'évolution d'un thème utilise cet index (vérifié avec `explain` : IXSCAN).

## Ce qui a été vérifié
- Le même job tourne **avec Hadoop** (`scripts/run_job.sh`) et **sans Hadoop** (`scripts/run_local.sh`) : les deux résultats sont identiques (comparés avec `diff`).
- Exécution mesurée sur **100 000 recherches générées** → **160 documents** (10 thèmes × 16 semaines), 91 lignes invalides comptées.
- Tests automatisés avec pytest, dont le cas fourni par le professeur : « 0, 0, 2 → 3 recherches, 2 sans résultat ».

## Lancer le projet (dans la VM, depuis la racine du dépôt, venv `~/venvs/bigdata` actif)
```bash
python3 data/generate.py --n 100000 --seed 42 --out-dir data/out
scripts/run_job.sh data/out/searches.jsonl data/out/themes.csv data/out/hadoop.tsv   # job Hadoop
scripts/run_local.sh data/out/searches.jsonl data/out/themes.csv data/out/local.tsv  # même job sans Hadoop
python load/load_mongo.py data/out/hadoop.tsv data/out/themes.csv
python load/queries.py top 5            # aussi : evolution <thème_id>, volume
python -m pytest -q                     # MongoDB doit tourner
python dashboard/app.py                 # http://localhost:5000 (NAT VirtualBox : hôte 5000 -> invité 5000)
```
Configuration : copier `.env.example` en `.env` (adresse MongoDB locale).

## Tableau de bord
- En titre : le thème au taux sans résultat le plus élevé.
- Grille : une ligne par thème (le pire en premier), une colonne par semaine ; chaque case montre le taux sans résultat et le nombre de recherches.
- **« Difficile à trouver »** : donné aux 3 pires thèmes **seulement si leur taux global est d'au moins 25 %** (seuil choisi pour ce projet).
- Courbe d'évolution d'un thème (cliquer sur un thème pour changer).
- Fonctionne hors ligne : Chart.js est inclus dans `dashboard/static/vendor/`.

| Évolution d'un thème | Haut du tableau de bord |
|---|---|
| ![Évolution](docs/captures/dashboard_evolution.png) | ![Haut du tableau de bord](docs/captures/dashboard_haut.png) |

## Technologies
Hadoop 3.5.0 (HDFS, YARN, Hadoop Streaming) · Python 3.12 · MongoDB 8.0 (pymongo) · Flask 3.1 · Chart.js 4.4 · HTML / CSS / JS · pytest · Bash · Ubuntu 24.04 (VirtualBox)

## Limites
- Données fictives : les conclusions dépendent des réglages du générateur.
- Hadoop à un seul nœud dans une VM : montre la méthode, pas les performances d'un vrai cluster.
- Le job utilise 1 reducer.
- Charger un autre jeu de données par-dessus garde les anciens documents (le chargeur fait des upserts, il ne supprime jamais).

## Auteur
Ilyass Bazri — [LinkedIn](https://www.linkedin.com/in/ilyass-bazri) · bazriilyass717@gmail.com
