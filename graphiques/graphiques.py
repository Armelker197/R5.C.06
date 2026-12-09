#!/usr/bin/env python3
"""Create the report figures. Usage: python graphiques.py --dsn "dbname=films" """
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from baremes import BAREMES, score
from movies_awards_model import analyse, build_factors, load_data

BEST = "Academy Award for Best Picture"
CRITERIA = [("duree", "longue"), ("cast", "10+"), ("budget", "moyen"), ("budget", "blockbuster"),
            ("genre", "drama"), ("genre", "historical"), ("genre", "biographical"),
            ("genre", "action"), ("genre", "family"), ("genre", "documentary")]
AWARDS = [BEST, "Academy Award for Best Director", "Academy Award for Best Costume Design",
          "Academy Award for Best Visual Effects", "Academy Award for Best Animated Feature",
          "Academy Award for Best Documentary Feature Film", "Palme d'Or",
          "Golden Raspberry Award for Worst Picture"]


def save(fig, out, name):
    fig.tight_layout()
    fig.savefig(out / name, dpi=150)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dsn", default="dbname=postgres")
    p.add_argument("--csv-dir")
    p.add_argument("--output", default="graphiques")
    args = p.parse_args()
    out = Path(args.output)
    out.mkdir(exist_ok=True)
    t = load_data(args.dsn, args.csv_dir)
    named = t["movie_awards"].merge(t["awards"], on="award_id")
    movies, factors = build_factors(t, 1927, 2014)    # design period only
    factors["value"] = factors.value.astype(str)
    films = set(movies.film_id)

    def stats_for(award):
        winners = set(named.film_id[named.award == award]) & films
        return analyse(factors, winners, 50) if winners else None

    # 1. Lift of each criterion for Best Picture nominations
    lift = stats_for(BEST).lift.reindex(CRITERIA).dropna().sort_values()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh([f"{f} : {v}" for f, v in lift.index], lift,
            color=np.where(lift > 1, "tab:green", "tab:red"))
    ax.axvline(1, color="black", linestyle="--")
    ax.set(title="Nomination au meilleur film (1927-2014)", xlabel="Lift (1 = moyenne)")
    save(fig, out, "1_lift_meilleur_film.png")

    # 2. Heatmap awards x criteria
    table = {}
    for award in AWARDS:
        stats = stats_for(award)
        if stats is not None:
            short = award.replace("Academy Award for Best", "Oscar").replace(" Award for", " :")
            table[short] = stats.lift.reindex(CRITERIA)
    heat = pd.DataFrame(table).T
    values = np.log2(heat.to_numpy(dtype=float))
    fig, ax = plt.subplots(figsize=(11, 6))
    image = ax.imshow(values, cmap="RdBu_r", vmin=-3, vmax=3, aspect="auto")
    ax.set_xticks(range(len(CRITERIA)), [v for _, v in CRITERIA], rotation=45, ha="right")
    ax.set_yticks(range(len(heat)), heat.index)
    for (i, j), v in np.ndenumerate(heat.to_numpy(dtype=float)):
        if np.isfinite(v):
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8,
                    color="white" if abs(values[i, j]) > 1.8 else "black")
    fig.colorbar(image, label="log2(lift)")
    ax.set_title("Lift par prix et par critère (vide : trop peu de films)")
    save(fig, out, "2_carte_prix_criteres.png")

    # 3. Precision and recall by threshold (design period, so the threshold is not tuned on test films)
    profiles = {}
    for row in factors.itertuples():
        profiles.setdefault(row.film_id, {}).setdefault(row.factor, set()).add(str(row.value))
    _, rules, _ = BAREMES["Grands prix dramatiques"]
    points = np.array([score(profiles.get(f, {}), rules)[0] for f in movies.film_id])
    truth = movies.film_id.isin(named.film_id[named.award == BEST]).to_numpy()
    thresholds = [s for s in range(1, 10) if (points >= s).any()]
    precision = [100 * truth[points >= s].mean() for s in thresholds]
    recall = [100 * (points[truth] >= s).mean() for s in thresholds]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(thresholds, precision, marker="o", label="Précision")
    ax.plot(thresholds, recall, marker="o", label="Rappel")
    ax.axvline(6, color="grey", linestyle="--", label="Seuil retenu")
    ax.set(title="Meilleur film : effet du seuil (1927-2014)", xlabel="Seuil", ylabel="%")
    ax.legend()
    save(fig, out, "3_seuil.png")

    # 4. Share of films where each information is known
    everything = t["movies"].drop_duplicates("film_id")
    total = len(everything)
    known = {"Durée": everything.runtime_min.notna().sum(),
             "Budget": everything.budget_usd.notna().sum(),
             "Genre": t["movie_genres"].film_id.nunique(),
             "Cast": t["movie_cast"].film_id.nunique()}
    share = pd.Series(known) / total * 100
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar_label(ax.bar(share.index, share), fmt="%.0f %%")
    ax.set(title=f"Informations renseignées ({total} films)", ylim=(0, 110))
    save(fig, out, "4_donnees_renseignees.png")
    print(f"Graphiques enregistrés dans {out.resolve()}")


if __name__ == "__main__":
    main()
