# R5.C.06 - Exploitation de la base de données
# Quels prix pour votre film ?

Mini-projet décisionnel : à partir de la durée, du budget, des genres, des langues et du cast d'un film, l'application indique les prix dont le profil se rapproche.

Le modèle n'utilise **aucun Machine Learning** : ce sont des barèmes à points écrits à la main, conçus sur les films de 1927 à 2014 et testés sur ceux de 2015 à 2025. Le résultat est une **ressemblance** avec des films déjà nommés, pas une probabilité.

## Équipe

Arwen JOBIT-BERNARD & Armel KERMANAC'H

## Données

- Source : [à compléter : site, API ou jeu de données]
- Contenu : 26 541 films, leurs genres, leur cast et leurs prix, dans les fichiers `movies.sql` (schéma) et `import.sql` (données).
- Limite connue : le budget n'est renseigné que pour environ 17 % des films.

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `app.py` | Application web (Streamlit) |
| `baremes.py` | Points et seuils des 9 familles de prix (à modifier ici uniquement) |
| `donnees.py` | Chargement, critères, lift et test des barèmes |
| `analyse.py` | Résultats de test et graphiques du rapport |
| `movies.sql`, `import.sql` | Création de la base et données |
| `requirements.txt` | Dépendances Python |

## Prérequis

- Python 3.10 ou plus
- Docker (ou un PostgreSQL déjà installé)

## Installation

### 1. Créer la base avec Docker

Depuis le dossier du dépôt :

```bash
docker run -d --name films-db -e POSTGRES_PASSWORD=films -e POSTGRES_DB=films -p 5432:5432 postgres:16
docker exec films-db pg_isready -h localhost       # repeat until "accepting connections"
docker cp movies.sql films-db:/tmp/movies.sql
docker cp import.sql films-db:/tmp/import.sql
docker exec films-db psql -U postgres -d films -q -f /tmp/movies.sql -f /tmp/import.sql
docker exec films-db psql -U postgres -d films -c "SELECT count(*) FROM movies.movies;"   # 26541
```

- Les messages `WARNING: Ligne ignorée` sont normaux : ils viennent des triggers du schéma.
- Si le port 5432 est déjà pris, utilisez `-p 5433:5432` et `port=5433` plus bas.
- `movies.sql` supprime et recrée le schéma `movies`.
- Les fois suivantes : `docker start films-db`.

### 2. Installer les dépendances Python

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

## Lancer l'application

Linux / macOS :

```bash
export MOVIES_DSN="dbname=films user=postgres password=films host=localhost port=5432"
streamlit run app.py
```

Windows (PowerShell) :

```powershell
$env:MOVIES_DSN="dbname=films user=postgres password=films host=localhost port=5432"
streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501 (le premier chargement prend un moment). Choisissez au moins un genre et une langue ; la durée, le budget et les acteurs affinent le résultat.

## Résultats et graphiques

```bash
python analyse.py --dsn "dbname=films user=postgres password=films host=localhost port=5432"
python analyse.py --dsn "..." --award "Academy Award for Best Picture"   # statistics of one award
```

La première commande affiche le test de chaque prix sur 2015-2025 et crée les images dans `graphiques/`. La seconde liste les critères les plus associés à un prix.

## Adapter un barème

Les points et les seuils sont dans `baremes.py`. Chaque famille a un seuil, une liste de règles `(critère, valeurs, points)` et les mots-clés des prix concernés. Après modification, relancez `analyse.py` : un prix n'apparaît dans l'application que si son barème fait au moins deux fois mieux que le hasard sur 2015-2025.

## Limites

- Ressemblance avec des films nommés, pas probabilité ni causalité.
- Les prix d'une même famille partagent le même barème.
- Budgets rares et non corrigés de l'inflation ; genre `animated` très peu présent.
- Les années 2015-2025 servent aussi à écarter les prix peu fiables : les chiffres affichés sont un peu optimistes.

## Dépannage

| Problème | Piste |
|---|---|
| `Base inaccessible` dans l'application | Vérifier `MOVIES_DSN`, le port (`docker ps`) et que le conteneur tourne |
| `container ... is not running` | `docker logs films-db` ; souvent le port est déjà utilisé |
| `psql` ou `docker` introuvable | Installer Docker, ou ajouter son dossier au `PATH` |
| Accents illisibles sous Windows | `$env:PGCLIENTENCODING="UTF8"` |
