DROP SCHEMA IF EXISTS movies CASCADE;
CREATE SCHEMA movies;
SET SCHEMA 'movies';

CREATE TABLE movies (
    film_id VARCHAR(50),
    title VARCHAR(255) NOT NULL,
    original_title VARCHAR(255),
    release_date DATE,
    release_year INT,
    runtime_min INT,
    color BOOLEAN,
    color_type VARCHAR(50),
    aspect_ratio VARCHAR(50),
    aspect_ratio_value FLOAT,
    genres TEXT,
    directors TEXT,
    countries TEXT,
    original_languages TEXT,
    mpa_rating VARCHAR(10),
    distribution_formats TEXT,
    production_companies TEXT,
    distributors TEXT,
    series VARCHAR(255),
    based_on VARCHAR(255),
    budget_usd BIGINT,
    box_office_usd BIGINT,
    rotten_tomatoes_pct FLOAT,
    metacritic_score INT,
    oscar_wins INT,
    oscar_nominations INT,
    n_cast INT,
    wikipedia_languages TEXT,
    imdb_id VARCHAR(50),
    tmdb_id INT,
    PRIMARY KEY (film_id)
);

CREATE TABLE movie_awards (
    film_id VARCHAR(50),
    outcome VARCHAR(10),
    award_id INT,
    award VARCHAR(255),
    year INT,
    PRIMARY KEY (film_id, award_id, year),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);

CREATE TABLE movie_cast (
    film_id VARCHAR(50),
    person_id VARCHAR(50),
    person VARCHAR(255),
    cast_order INT,
    PRIMARY KEY (film_id, person_id),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);

CREATE TABLE movie_crew (
    film_id VARCHAR(50),
    role VARCHAR(255),
    person_id VARCHAR(50),
    person VARCHAR(255),
    PRIMARY KEY (film_id, person_id),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);

CREATE TABLE movie_genres (
    film_id VARCHAR(50),
    genre_id INT,
    genre VARCHAR(100),
    PRIMARY KEY (film_id, genre_id),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);

COPY movies.movies
FROM '/home/etudiant/Documents/R5.C.06/Mini-projet/movies.csv'
WITH (
    FORMAT csv,
    HEADER true,
    DELIMITER ',',
    NULL 'NULL',
    QUOTE '"',
    ESCAPE '"',
    ENCODING 'UTF8'
);

COPY movies.movie_awards
FROM '/home/etudiant/Documents/R5.C.06/Mini-projet/movie_awards.csv'
WITH (
    FORMAT csv,
    HEADER true,
    DELIMITER ',',
    NULL 'NULL',
    QUOTE '"',
    ESCAPE '"',
    ENCODING 'UTF8'
);

COPY movies.movie_cast
FROM '/home/etudiant/Documents/R5.C.06/Mini-projet/movie_cast.csv'
WITH (
    FORMAT csv,
    HEADER true,
    DELIMITER ',',
    NULL 'NULL',
    QUOTE '"',
    ESCAPE '"',
    ENCODING 'UTF8'
);

COPY movies.movie_crew
FROM '/home/etudiant/Documents/R5.C.06/Mini-projet/movie_crew.csv'
WITH (
    FORMAT csv,
    HEADER true,
    DELIMITER ',',
    NULL 'NULL',
    QUOTE '"',
    ESCAPE '"',
    ENCODING 'UTF8'
);

COPY movies.movie_genres
FROM '/home/etudiant/Documents/R5.C.06/Mini-projet/movie_genres.csv'
WITH (
    FORMAT csv,
    HEADER true,
    DELIMITER ',',
    NULL 'NULL',
    QUOTE '"',
    ESCAPE '"',
    ENCODING 'UTF8'
);
