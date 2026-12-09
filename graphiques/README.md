# Quels prix pour votre film ?

Application web qui compare le profil d’un film à des **barèmes à points écrits à la main** (sans Machine Learning) et liste les prix pour lesquels il atteint le seuil.

## Fichiers

| Fichier | Rôle |
|---|---|
| `app.py` | Application Streamlit |
| `baremes.py` | Points et seuils des 9 familles de prix |
| `movies_awards_model.py` | Chargement des données et statistiques par prix |
| `movies_prediction.py` | Test du barème « meilleur film » (facultatif) |
| `graphiques.py` | Figures du rapport |
| `requirements.txt` | Dépendances Python |
| `movies.sql`, `import.sql` | Schéma et données (à ajouter dans le même dossier) |

## Prérequis

Python 3.10 ou plus, et PostgreSQL.

## 1. Créer la base (une seule fois)

```bash
createdb -U postgres films
psql -U postgres -d films -f movies.sql -f import.sql
```

Les deux fichiers doivent être dans la même commande, car `movies.sql` sélectionne le schéma utilisé par `import.sql`. Attention : `movies.sql` supprime le schéma `movies` s’il existe.

Sous Windows, si les accents posent problème, définir d’abord `$env:PGCLIENTENCODING="UTF8"`. Les messages `WARNING: Ligne ignorée` sont normaux (triggers).

## 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

## 3. Lancer l’application

Linux / macOS :

```bash
export MOVIES_DSN="dbname=films user=postgres password=VOTRE_MDP host=localhost"
streamlit run app.py
```

Windows (PowerShell) :

```powershell
$env:MOVIES_DSN="dbname=films user=postgres password=VOTRE_MDP host=localhost"
streamlit run app.py
```

L’application s’ouvre sur http://localhost:8501. Le premier chargement prend un moment. Choisir au moins un genre et une langue.

## Autres commandes

```bash
python movies_awards_model.py --dsn "dbname=films user=postgres password=VOTRE_MDP host=localhost" --list
python movies_awards_model.py --dsn "..." --award "Academy Award for Best Picture"
python movies_prediction.py --dsn "..."
python graphiques.py --dsn "..."      # images dans graphiques/
```

## Limites

- Le score mesure une ressemblance avec les films nommés, pas une probabilité.
- Les prix d’une même famille partagent le même barème.
- Les barèmes sont conçus sur 1927-2014 et testés sur 2015-2025. Ces années servent aussi à écarter les prix peu fiables, donc les chiffres sont un peu optimistes.
- Budgets souvent absents et non corrigés de l’inflation.
