# Quels prix pour votre film ? Un modèle décisionnel sans Machine Learning

**Mini-projet décisionnel – BUT – IUT de Lannion**
Groupe : Arwen JOBIT--BERNARD & Armel KERMANAC'H · Date : [date] · Dépôt : [GitHub](https://github.com/Armelker197/R5.C.06)

---

## 1. Introduction

### 1.1 Problème

Chaque année, des centaines de films sont candidats à des récompenses (Oscars, Palme d'Or, Golden Globes, etc.). Les producteurs, les distributeurs et les festivals se demandent à quels prix un film peut prétendre et quelles caractéristiques favorisent une nomination : sa durée, son budget, son genre, sa langue ou l'expérience de sa distribution.

**Question posée :** *quelles caractéristiques d'un film sont associées à l'obtention d'une nomination ou d'un prix donné, et peut-on s'en servir pour repérer les films au profil d'un prix ?*

### 1.2 Objectifs et contraintes

- Construire un **modèle mathématique ou statistique hors Machine Learning**, comme le demandent les consignes.
- Évaluer ce modèle sur des films qui n'ont pas servi à le concevoir.
- Fournir une application de démonstration : on saisit un film, elle classe les prix dont le profil est proche.

Le résultat est une **ressemblance avec des films déjà nommés**. Ce n'est pas une probabilité, et le modèle ne démontre aucune causalité.

### 1.3 Plan

Le rapport présente les données (section 2), la méthode (section 3), les résultats (section 4), puis une analyse critique (section 5).

---

## 2. Analyse des données

### 2.1 Source et contenu

- **Source :** [Jeu de données](https://www.kaggle.com/datasets/danielaijdkx/movie-metadata-genre-crew-color-tech-specs).
- **Stockage :** base PostgreSQL (schéma `movies`), créée avec `movies.sql` et alimentée par `import.sql`.
- **Contenu :** 26 541 films (de 1896 à 2027), 1 680 prix, 310 543 liens film-acteur, 490 genres et 22 401 liens film-prix, dont 9 200 victoires et 13 201 nominations.

La table centrale `movies` est reliée par trois tables d'association aux prix, aux acteurs et aux genres :

| Table | Rôle |
|---|---|
| `movies` | Un film : titre, année, durée, budget, recettes, langues, réalisateurs, pays, etc. |
| `awards`, `movie_awards` | Les prix, et leurs nominations ou victoires par film |
| `casting`, `movie_cast` | Les acteurs, et leur présence dans chaque film |
| `genres`, `movie_genres` | Les genres, et leur association aux films |

[Insérer ici le schéma de la base (diagramme entité-relation).]

### 2.2 Qualité des données

![Part des films pour lesquels chaque information est renseignée](graphiques/4_donnees_renseignees.png)

Certaines informations sont presque complètes (titre, année, pays, genres : plus de 97 %, durée : 96 %, cast : 93 %). D'autres sont très lacunaires :

- le **budget** n'est renseigné que pour **17 %** des films et les **recettes** pour **15 %** ;
- seuls **26 %** des films ont au moins un prix dans la base ;
- certains liens sont orphelins : 1 725 liens film-genre et 176 liens film-prix pointent vers un identifiant absent, à cause de triggers du schéma qui ignorent les doublons de libellé.

Ces limites ont orienté le choix des critères : les recettes, trop rares, sont écartées, et le budget n'est utilisé que lorsqu'il est connu.

### 2.3 Répartition des films

![Nombre de films par décennie](graphiques/5_films_par_decennie.png)

Le nombre de films croît fortement avec le temps (5 509 films dans les années 2010 contre 884 dans les années 1930). Les périodes anciennes pèsent donc peu dans les statistiques. Le drame domine largement (13 183 films), loin devant la comédie (4 810) et l'action (3 725) :

![Genres les plus fréquents](graphiques/7_genres_frequents.png)

Le genre « animated » ne concerne que 74 films : l'animation est donc mal représentée par les genres.

### 2.4 Les prix

![Prix avec le plus de films](graphiques/6_prix_les_plus_frequents.png)

Les prix les plus fournis sont des Oscars, auxquels s'ajoutent des listes comme les *Top Ten Films* du National Board of Review. Un prix est exploitable s'il compte assez de nominations pour être décrit puis testé : 40 prix remplissent cette condition.

### 2.5 Liens entre les variables

![Corrélations de Spearman entre variables numériques](graphiques/8_correlations.png)

Les corrélations de Spearman (corrélation des rangs, adaptée aux distributions très asymétriques) montrent :

- un lien fort entre **budget et recettes** (0,77) ;
- un lien modéré entre l'**année et le budget** (0,58), les budgets récents étant plus élevés ;
- des nominations et des victoires aux Oscars liées entre elles (0,56) ;
- **aucun lien entre le budget et les nominations aux Oscars** (0,00) : un gros budget ne fait pas gagner de nominations.

### 2.6 Problématiques clés

1. Quelles caractéristiques distinguent les films nommés des autres, prix par prix ?
2. Comment regrouper des prix qui se ressemblent pour construire des barèmes robustes malgré le faible nombre de nominations ?
3. Comment vérifier honnêtement qu'un barème fonctionne sur des films qu'il n'a pas vus ?

---

## 3. Méthodologie

### 3.1 Principe

Le modèle est une **classification à base de règles** (scoring multicritère non automatisé) : on attribue des points à un film selon ses caractéristiques, puis on le déclare « au profil du prix » si son score dépasse un seuil. Les règles et les points sont **choisis par les auteurs** à partir de statistiques descriptives. Aucun algorithme n'ajuste de poids automatiquement.

### 3.2 Critères retenus

| Critère | Classes |
|---|---|
| Durée | courte (95 min ou moins), standard (96 à 120), longue (plus de 120) |
| Budget | petit (moins de 5 M$), moyen (5 à 30), gros (30 à 100), blockbuster (plus de 100) |
| Cast | nombre d'acteurs « expérimentés » : 0-2, 3-9, 10 ou plus |
| Genres | genres de la base |
| Langue | anglais ou non anglais (anglais absent de la liste des langues d'origine) |

Un acteur est dit **expérimenté** s'il a joué, **une année antérieure**, dans un film ayant remporté un prix. Cette condition évite d'utiliser une information postérieure au film.

Les recettes et les nominations ne sont pas des critères : elles ne sont connues qu'après la sortie, ou trop rarement.

### 3.3 Le lift

Pour chaque valeur d'un critère et chaque prix, on calcule le taux de nomination parmi les films qui possèdent cette valeur, avec un lissage pour éviter les taux extrêmes sur de petits effectifs :

$$ \text{taux lissé} = \frac{k + m\,p_0}{n + m} \qquad \text{lift} = \frac{\text{taux lissé}}{p_0} $$

où *k* est le nombre de films nommés ayant la valeur, *n* le nombre de films ayant la valeur, *p₀* le taux de nomination de l'ensemble des films pour ce critère et *m* = 20 la force du lissage. Un lift de 2 signifie qu'un film ayant cette caractéristique est nommé deux fois plus souvent que la moyenne ; un lift inférieur à 1 est défavorable.

### 3.4 Barèmes à points

Les critères au lift élevé reçoivent des points, et un seuil est fixé pour chaque barème. Pour les 40 prix, le nombre de nominations est trop faible pour un barème par prix : on les regroupe en **9 familles** (grands prix dramatiques, reconstitution et musique, actrices et scénario original, grand spectacle, animation et jeunesse, documentaire, cinéma d'auteur européen, film en langue étrangère, Razzies). Chaque prix est rattaché à une famille par des mots-clés de son nom.

Exemple, famille « grand spectacle » (seuil de 6 points) :

| Règle | Points |
|---|---|
| Budget supérieur à 100 M$ | +4 |
| Budget de 30 à 100 M$ | +2 |
| Durée supérieure à 120 min | +3 |
| Genre action, aventure, science-fiction, super-héros ou catastrophe | +3 |

Les points et seuils sont écrits dans `baremes.py`.

### 3.5 Validation

- **Conception** : films de 1927 à 2014 (1927 est l'année de la première cérémonie des Oscars).
- **Test** : films de 2015 à 2025, jamais utilisés pour fixer les points.

On mesure, par prix, le **rappel** (part des films nommés repérés) et la **part de films signalés** parmi tous les films. Un prix n'est conservé que si le rappel est au moins **deux fois supérieur** à la part de films signalés, c'est-à-dire si le barème fait deux fois mieux que le hasard.

### 3.6 Application de démonstration

Une application Streamlit (`app.py`) permet de saisir la durée, le budget, les genres, les langues et les acteurs d'un film. Elle affiche les prix dont le barème est atteint, le détail des points et la fiabilité mesurée sur 2015-2025.

---

## 4. Résultats

### 4.1 Ce qui est associé à une nomination au meilleur film

![Lift de chaque critère pour une nomination au meilleur film (1927-2014)](graphiques/1_lift_meilleur_film.png)

Sur 1927-2014, 519 films sur 20 367 (2,5 %) ont été nommés au meilleur film. Les critères favorables sont :

- la **durée longue** (lift 2,9), les genres **biographique** (2,8) et **historique** (2,7) ;
- un **cast expérimenté** de 10 acteurs ou plus (2,4).

Sont défavorables : le budget blockbuster (0,6), le genre action (0,5) et le documentaire (quasiment nul). Le budget moyen est proche de la moyenne (1,1).

### 4.2 Des prix aux profils différents

![Lift par prix et par critère](graphiques/2_carte_prix_criteres.png)

Les profils changent selon le prix : les effets visuels sont associés aux blockbusters, les costumes aux films historiques et biographiques, le documentaire à son genre. Un seul barème ne conviendrait pas pour tous les prix, d'où les 9 familles.

### 4.3 Le rôle de la langue

La langue n'a pas d'effet global : 28,7 % des films avec de l'anglais ont reçu au moins un prix, contre 27,7 % des films sans anglais. Elle oriente en revanche vers certains prix :

| Prix (avant 2015) | Films avec anglais | Films sans anglais |
|---|---|---|
| Oscar du meilleur film | 3,9 % | 0,1 % |
| Oscar de la meilleure réalisation | 3,1 % | 0,3 % |
| Oscar des costumes | 1,8 % | 0,3 % |

Cet effet vient surtout de la nature de ces prix, qui récompensent presque exclusivement des films anglophones.

### 4.4 Choix du seuil pour le meilleur film

![Précision et rappel selon le seuil (1927-2014)](graphiques/3_seuil.png)

Monter le seuil augmente la précision mais fait chuter le rappel. Le seuil de **6 points sur 9** est un compromis, choisi sur la période de conception.

### 4.5 Test sur 2015-2025 (meilleur film)

| | Conception (1927-2014) | Test (2015-2025) |
|---|---|---|
| Films nommés | 519 sur 20 367 | 86 sur 5 031 |
| Films signalés (seuil 6) | 1 318 | 350 |
| Précision | 14,3 % | **10,3 %** |
| Rappel | 36,2 % | **41,9 %** |
| Précision au hasard | 2,5 % | 1,7 % |

Sur des films non utilisés pour concevoir le barème, un film signalé est nommé **6 fois plus souvent** qu'un film pris au hasard, et 42 % des films nommés sont repérés. En revanche, 9 films signalés sur 10 ne sont pas nommés.

### 4.6 Résultats sur l'ensemble des prix

Après le filtre « au moins deux fois mieux que le hasard » sur 2015-2025, **40 prix** sont conservés. Par exemple :

- Golden Globe du film en langue non anglaise : rappel de 75 % pour 19 % de films signalés ;
- *International Submission* aux Oscars : rappel de 72 % pour 19 % de films signalés.

La liste complète est affichée par `python analyse.py`. La fiabilité est très variable d'un prix à l'autre.

### 4.7 Démonstration

[Insérer une ou deux captures de l'application avec un film test, par exemple un film historique de 150 minutes avec un cast expérimenté, et le classement obtenu.]

---

## 5. Analyse critique

### 5.1 Forces

- Un modèle **lisible et justifiable** : chaque point peut être expliqué par une statistique.
- Une **validation honnête** : les barèmes sont testés sur une période qui n'a pas servi à les concevoir.
- Une **application fonctionnelle** couvrant 40 prix, avec la fiabilité affichée à côté de chaque résultat.
- Une analyse des données qui justifie les choix (valeurs manquantes, corrélations, lifts).

### 5.2 Faiblesses

- **Ressemblance, pas prédiction** : le barème ne calcule aucune probabilité, et une association statistique ne prouve aucune cause. Un budget moyen n'« entraîne » pas une nomination.
- **Précision modeste** : pour le meilleur film, 9 films signalés sur 10 ne sont pas nommés.
- **Données lacunaires** : budget connu pour 17 % des films seulement et non corrigé de l'inflation ; seuls 26 % des films ont un prix dans la base, ce qui peut fausser les taux.
- **Genre « animated » rare** (74 films) : l'animation est mal repérée, le barème correspondant s'appuie surtout sur « family » et « children's ».
- **Regroupement par familles** : les prix d'une même famille partagent le même barème, et le rattachement par mots-clés peut mal classer certains prix.
- **Test légèrement optimiste** : les années 2015-2025 servent aussi à écarter les prix peu fiables.
- **Informations connues tardivement** : la durée et la distribution finales ne sont connues qu'une fois le film réalisé.
- **Choix des points subjectif** : un autre groupe aurait pu retenir d'autres points, avec des résultats proches mais différents.
- **Triggers du schéma** : ils ont fait perdre des liens (genres, prix), faiblement mais réellement.

### 5.3 Pistes d'amélioration

1. Corriger le budget de l'inflation et compléter les données manquantes.
2. Ajouter le réalisateur et les sociétés de production, déjà présents dans la base.
3. Construire un barème par prix pour les plus fréquents (meilleur film, meilleure réalisation).
4. Corriger le schéma pour ne plus perdre de liens (genres équivalents fusionnés plutôt qu'ignorés).
5. Étudier l'évolution du profil des films nommés par décennie (analyse de tendances).
6. Mesurer la stabilité des résultats lorsqu'on modifie légèrement les points et les seuils.

---

## Conclusion

Le projet montre qu'avec des statistiques simples, un barème fait à la main repère environ 42 % des films nommés au meilleur film, six fois mieux que le hasard, sur des films qu'il n'a pas vus. La principale limite est la qualité des données et la modestie de la précision : le modèle sert à **repérer des profils**, pas à annoncer des résultats.

---

## Annexes

### A. Lancer le projet

Les instructions complètes sont dans le `README.md` du dépôt : création de la base avec Docker, installation des dépendances (`pip install -r requirements.txt`) puis `streamlit run app.py`.

### B. Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `app.py` | Application web |
| `baremes.py` | Points et seuils des 9 familles |
| `donnees.py` | Chargement, critères, lift, évaluation |
| `analyse.py` | Résultats de test et graphiques |
| `movies.sql`, `import.sql` | Schéma et données |

### C. Répartition des rôles

| Membre | Rôle |
|---|---|
| Arwen JOBIT--BERNARD | [à compléter] |
| Armel KERMANAC'H | [à compléter] |
