"""Hand-written scorecards. Edit points and thresholds here.

Each rule is (criterion, accepted values, points). A rule counts once, even if
several of its values match. Designed from 1927-2014 statistics.
"""
LONG = ("duree", {"longue"}, 3)
CAST = ("cast", {"10+"}, 2)
DRAMA = ("genre", {"drama"}, 1)

BAREMES = {
    "Grands prix dramatiques": (6, [LONG, CAST, DRAMA,
        ("genre", {"epic", "historical", "biographical", "crime drama"}, 3)],
        ["Best Picture", "Best Director", "Academy Award for Best Actor",
         "Best Supporting Actor", "Adapted Screenplay", "Best Film Editing",
         "Best Cinematography", "National Board of Review", "Motion Picture – Drama",
         "BAFTA Award for Best Film"]),
    "Reconstitution et musique": (6, [LONG, CAST,
        ("genre", {"epic", "historical"}, 4), ("genre", {"biographical", "romance"}, 2)],
        ["Costume Design", "Production Design", "Best Original Score"]),
    "Actrices et scénario original": (5, [CAST, DRAMA,
        ("genre", {"romance", "melodrama", "biographical", "crime drama", "coming-of-age"}, 3),
        ("budget", {"petit", "moyen"}, 2)],
        ["Academy Award for Best Actress", "Best Supporting Actress", "Original Screenplay"]),
    "Grand spectacle": (6, [("budget", {"blockbuster"}, 4), ("budget", {"gros"}, 2), LONG,
        ("genre", {"action", "adventure", "science fiction", "superhero", "disaster"}, 3)],
        ["Visual Effects", "Academy Award for Best Sound", "Makeup", "Saturn Award", "Hugo Award"]),
    "Animation et jeunesse": (6, [("genre", {"animated", "animation"}, 5),
        ("genre", {"family", "children's"}, 3), ("budget", {"gros", "blockbuster"}, 2)],
        ["Annie Award", "Animated Feature", "Children", "Annecy", "Kids' Choice"]),
    "Documentaire": (6, [("genre", {"documentary"}, 6)], ["Documentary Feature"]),
    "Cinéma d’auteur européen": (6, [("langue", {"non anglais"}, 3), LONG, DRAMA,
        ("genre", {"coming-of-age", "war", "historical", "art"}, 2)],
        ["European Film", "Palme", "Golden Lion", "Golden Bear", "César", "David di Donatello",
         "Grand Prix", "Grand Jury Prize"]),
    "Film en langue étrangère": (5, [("langue", {"non anglais"}, 4), DRAMA,
        ("genre", {"historical", "war", "art"}, 2)],
        ["International Feature", "Non-English", "International Submission", "Foreign"]),
    "Razzies (pires films)": (5, [("budget", {"gros", "blockbuster"}, 3), ("langue", {"anglais"}, 1),
        ("genre", {"action", "adventure", "fantasy", "thriller", "musical"}, 2)],
        ["Raspberry"]),
}


def score(profile, rules):
    """profile: {criterion: set of values}. Returns (points, explanation)."""
    hits = [(c, p, v & profile.get(c, set())) for c, v, p in rules]
    hits = [(c, p, found) for c, p, found in hits if found]
    return (sum(p for _, p, _ in hits),
            ", ".join(f"+{p} {c} {'/'.join(sorted(f))}" for c, p, f in hits))
