"""Data loading, film criteria, lift statistics and evaluation of the scorecards."""
import numpy as np
import pandas as pd
import psycopg2

from baremes import BAREMES, score

SPLIT = 2014          # grids designed up to this year, tested on later films
QUERIES = {
    "movies": "SELECT film_id, release_year, runtime_min, budget_usd, original_languages "
              "FROM movies.movies",
    "awards": "SELECT award_id, award FROM movies.awards",
    "movie_awards": "SELECT film_id, award_id, outcome FROM movies.movie_awards",
    "genres": "SELECT genre_id, genre FROM movies.genres",
    "movie_genres": "SELECT film_id, genre_id FROM movies.movie_genres",
    "casting": "SELECT person_id, person FROM movies.casting",
    "movie_cast": "SELECT film_id, person_id FROM movies.movie_cast",
}


def load_data(dsn):
    """Load all tables from PostgreSQL."""
    conn = psycopg2.connect(dsn)
    try:
        tables = {}
        with conn.cursor() as cur:
            for name, sql in QUERIES.items():
                cur.execute(sql)
                tables[name] = pd.DataFrame(cur.fetchall(),
                                            columns=[c[0] for c in cur.description])
        return tables
    finally:
        conn.close()


def winning_films(t):
    awards = t["movie_awards"]
    return set(awards.film_id[awards.outcome.str.lower() == "won"])


def build_factors(t, start=1927, end=2025):
    """Return the films of a period and a long table (film_id, factor, value)."""
    movies = t["movies"].copy()
    for col in ["release_year", "runtime_min", "budget_usd"]:
        movies[col] = pd.to_numeric(movies[col], errors="coerce")

    # Experienced actor: played in an award-winning film in an EARLIER year
    roles = t["movie_cast"].merge(movies[["film_id", "release_year"]], on="film_id")
    first = roles[roles.film_id.isin(winning_films(t))].groupby("person_id").release_year.min()
    roles["experienced"] = roles.person_id.map(first) < roles.release_year
    count = movies.film_id.map(roles.groupby("film_id").experienced.sum())

    movies["budget"] = pd.cut(movies.budget_usd, [1e4, 5e6, 3e7, 1e8, np.inf],
                              labels=["petit", "moyen", "gros", "blockbuster"])
    movies["duree"] = pd.cut(movies.runtime_min, [0, 95, 120, np.inf],
                             labels=["courte", "standard", "longue"])
    movies["cast"] = pd.cut(count, [-1, 2, 9, np.inf], labels=["0-2", "3-9", "10+"])
    movies = movies[movies.release_year.between(start, end)]

    base = movies.melt("film_id", ["budget", "duree", "cast"], "factor", "value").dropna()
    genres = t["movie_genres"].merge(t["genres"], on="genre_id")
    genres = genres[genres.film_id.isin(movies.film_id)][["film_id", "genre"]]
    genres = genres.drop_duplicates().rename(columns={"genre": "value"}).assign(factor="genre")
    lang = movies[["film_id", "original_languages"]].dropna()
    lang = lang.assign(value=lang.original_languages.str.split("|")).explode("value")
    lang = lang[["film_id", "value"]].assign(factor="langue")
    factors = pd.concat([base, genres, lang], ignore_index=True)
    factors["value"] = factors.value.astype(str)
    return movies, factors


def build_profiles(factors):
    """{film_id: {criterion: set of values}}, the format expected by score()."""
    profiles = {}
    for row in factors.itertuples():
        profiles.setdefault(row.film_id, {}).setdefault(row.factor, set()).add(row.value)
    for profile in profiles.values():
        if "langue" in profile:
            profile["langue"] = {"anglais" if "English" in profile["langue"] else "non anglais"}
    return profiles


def awards_by_name(t):
    named = t["movie_awards"].merge(t["awards"], on="award_id")
    return named.groupby("award").film_id.apply(set)


def evaluate(t):
    """{award: (family, recall, share flagged)} on films released after SPLIT."""
    _, factors = build_factors(t, SPLIT + 1, 2025)
    profiles = build_profiles(factors)
    by_award = awards_by_name(t)
    models = {}
    for family, (threshold, rules, patterns) in BAREMES.items():
        flagged = {f for f, p in profiles.items() if score(p, rules)[0] >= threshold}
        share = len(flagged) / len(profiles)
        for award, nominated in by_award.items():
            tested = nominated & set(profiles)
            if award in models or len(tested) < 10 or not any(p in award for p in patterns):
                continue
            recall = len(tested & flagged) / len(tested)
            if share and recall >= 2 * share:       # at least twice better than chance
                models[award] = (family, recall, share)
    return models


def lift_table(factors, films, winners, min_films=50, m=20):
    """Smoothed rate and lift of an award for every criterion value."""
    data = factors[factors.film_id.isin(films)]
    data = data.assign(hit=data.film_id.isin(winners))
    stats = data.groupby(["factor", "value"]).hit.agg(k="sum", n="size")
    stats = stats[stats.n >= min_films].copy()
    p0 = data.groupby("factor").hit.mean().reindex(stats.index.get_level_values(0)).to_numpy()
    stats["rate"] = (stats.k + m * p0) / (stats.n + m)
    stats["lift"] = stats.rate / p0
    return stats.sort_values("lift", ascending=False)
