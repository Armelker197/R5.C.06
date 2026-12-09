"""Web app with hand-written scorecards (see baremes.py). Run: streamlit run app.py

Set the database with the MOVIES_DSN environment variable.
"""
import os

import pandas as pd
import streamlit as st

from baremes import BAREMES, score
from donnees import build_factors, evaluate, load_data, winning_films

DSN = os.environ.get("MOVIES_DSN", "dbname=films")


@st.cache_resource(show_spinner="Chargement des données (une seule fois)…")
def prepare():
    tables = load_data(DSN)
    _, factors = build_factors(tables)
    cast = tables["movie_cast"]
    experienced = set(cast.person_id[cast.film_id.isin(winning_films(tables))])
    frequent = cast.person_id.value_counts()
    people = tables["casting"]
    people = people[people.person_id.isin(frequent[frequent >= 5].index)]
    names = dict(zip(people.person_id, people.person))
    values = {f: sorted(factors.value[factors.factor == f].value_counts()
                        .loc[lambda s: s >= 50].index) for f in ["genre", "langue"]}
    return evaluate(tables), names, experienced, values


def predict(models, profile):
    """List the awards whose family grid reaches its threshold."""
    rows = []
    for award, (family, recall, share) in models.items():
        threshold, rules, _ = BAREMES[family]
        points, why = score(profile, rules)
        if points >= threshold:
            rows.append({"Prix": award, "Correspondance": "Forte" if points >= threshold + 2
                         else "Moyenne", "Score": f"{points} (seuil {threshold})",
                         "Détail": why, "Barème": family,
                         "Fiabilité": f"retrouve {recall:.0%} des nommés "
                                      f"en signalant {share:.0%} des films"})
    return pd.DataFrame(rows)


st.set_page_config(page_title="Profil à récompenses", page_icon="🎬", layout="wide")
st.title("Quels prix pour votre film ?")
try:
    models, names, experienced, values = prepare()
except Exception as exc:
    st.error(f"Base inaccessible : vérifiez la variable MOVIES_DSN. Détail : {exc}")
    st.stop()

st.caption(f"{len(models)} prix disponibles. Il s'agit d'une ressemblance avec les films "
           "nommés par le passé, pas d'une probabilité.")
left, right = st.columns([1, 2])
with left:
    runtime = st.number_input("Durée (minutes)", 1, 400, 110)
    budget = st.number_input("Budget (millions de $, 0 si inconnu)", 0.0, 500.0, 0.0)
    genres = st.multiselect("Genres", values["genre"])
    languages = st.multiselect("Langues", values["langue"])
    actors = st.multiselect("Acteurs", list(names), format_func=names.get)
    count = len(set(actors) & experienced)
    st.write(f"Acteurs déjà vus dans un film primé : {count}")

# Same class limits as in build_factors
rows = [("duree", "courte" if runtime <= 95 else "standard" if runtime <= 120 else "longue")]
if actors:
    rows.append(("cast", "0-2" if count <= 2 else "3-9" if count <= 9 else "10+"))
if budget > 0.01:
    rows.append(("budget", "petit" if budget <= 5 else "moyen" if budget <= 30
                 else "gros" if budget <= 100 else "blockbuster"))
rows += [("genre", g) for g in genres] + [("langue", v) for v in languages]

with right:
    if not genres or not languages:
        st.info("Choisissez au moins un genre et une langue.")
    else:
        profile = {}
        for factor, value in rows:
            profile.setdefault(factor, set()).add(value)
        profile["langue"] = {"anglais"} if "English" in languages else {"non anglais"}
        result = predict(models, profile)
        if result.empty:
            st.warning("Ce profil n’atteint le seuil d’aucun barème.")
        else:
            result = result.sort_values("Correspondance")
            st.dataframe(result, hide_index=True, width="stretch", height=600)
