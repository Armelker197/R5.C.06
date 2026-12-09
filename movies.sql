DROP SCHEMA IF EXISTS movies CASCADE;
CREATE SCHEMA movies;
SET SCHEMA 'movies';

CREATE TABLE movies (
    film_id VARCHAR(50) DEFAULT NULL,
    title VARCHAR(255) NOT NULL,
    original_title VARCHAR(255) DEFAULT NULL,
    release_date DATE DEFAULT NULL,
    release_year INT DEFAULT NULL,
    runtime_min FLOAT DEFAULT NULL,
    directors TEXT DEFAULT NULL,
    countries TEXT DEFAULT NULL,
    original_languages TEXT DEFAULT NULL,
    production_companies TEXT DEFAULT NULL,
    distributors TEXT DEFAULT NULL,
    budget_usd FLOAT DEFAULT NULL,
    box_office_usd FLOAT DEFAULT NULL,
    oscar_wins INT DEFAULT 0,
    oscar_nominations INT DEFAULT 0,
    imdb_id VARCHAR(50) DEFAULT NULL,
    tmdb_id INT DEFAULT NULL,
    PRIMARY KEY (film_id)
);
CREATE TABLE awards(
    award_id VARCHAR(50),
    award VARCHAR(255),
    PRIMARY KEY (award_id)
);

CREATE TABLE movie_awards (
    film_id VARCHAR(50),
    outcome VARCHAR(10),
    award_id VARCHAR(50),
    year INT DEFAULT NULL,
    PRIMARY KEY (film_id, award_id),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);

CREATE TABLE casting (
    person_id VARCHAR(50),
    person VARCHAR(255),
    PRIMARY KEY (person_id)
);

CREATE TABLE movie_cast (
    film_id VARCHAR(50),
    person_id VARCHAR(50),
    PRIMARY KEY (film_id, person_id),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);

/*
CREATE TABLE movie_crew (
    film_id VARCHAR(50),
    role VARCHAR(255),
    person_id VARCHAR(50),
    person VARCHAR(255),
    PRIMARY KEY (film_id, person_id),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);
*/
CREATE TABLE genres (
    genre_id VARCHAR(50),
    genre VARCHAR(100),
    PRIMARY KEY (genre_id)
);
    
CREATE TABLE movie_genres (
    film_id VARCHAR(50),
    genre_id VARCHAR(50),
    PRIMARY KEY (film_id, genre_id),
    FOREIGN KEY (film_id) REFERENCES movies(film_id)
);


-- Empeche l'ajout des lignes sans titre ET titre original
CREATE OR REPLACE FUNCTION movies.reject_missing_titles()
RETURNS TRIGGER AS $$
BEGIN
    IF (NEW.title IS NULL OR TRIM(NEW.title) = '')
       AND (NEW.original_title IS NULL OR TRIM(NEW.original_title) = '') THEN
        RAISE WARNING 'Ligne ignorée : ni titre ni titre original (film_id = %)', NEW.film_id;
        RETURN NULL;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_movies_require_title
BEFORE INSERT ON movies.movies
FOR EACH ROW
EXECUTE FUNCTION movies.reject_missing_titles();


-- Si pas de titre -> on met le titre original
CREATE OR REPLACE FUNCTION movies.set_default_title()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.title IS NULL OR TRIM(NEW.title) = '' THEN
        NEW.title := NEW.original_title;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_movies_default_title
BEFORE INSERT OR UPDATE ON movies.movies
FOR EACH ROW
EXECUTE FUNCTION movies.set_default_title();

-- Evite les doublons dans la table awards
CREATE OR REPLACE FUNCTION movies.reject_duplicate_awards()
RETURNS TRIGGER AS $$
BEGIN
    -- Skip awards without a real label (name missing or equal to the id)
    IF NEW.award IS NULL
       OR TRIM(NEW.award) = ''
       OR NEW.award = NEW.award_id THEN
        RAISE WARNING 'Ligne ignorée : award sans libellé (award_id = %)', NEW.award_id;
        RETURN NULL;
    END IF;

    -- Skip duplicates (same award_id OR same label)
    IF EXISTS (
        SELECT 1
        FROM movies.awards a
        WHERE a.award_id = NEW.award_id
           OR a.award = NEW.award
    ) THEN
        RAISE WARNING 'Ligne ignorée : award déjà présent (award_id = %, award = %)',
                      NEW.award_id, NEW.award;
        RETURN NULL;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_awards_no_duplicate
BEFORE INSERT ON movies.awards
FOR EACH ROW
EXECUTE FUNCTION movies.reject_duplicate_awards();


-- Merges a duplicate (film_id, award_id) into the existing row:
--   * outcome becomes 'won' if the new row is 'won'
--   * year is filled in if it is missing in the existing row
CREATE OR REPLACE FUNCTION movies.merge_duplicate_movie_awards()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE movies.movie_awards m
    SET outcome = CASE
                      WHEN LOWER(NEW.outcome) = 'won' THEN NEW.outcome
                      ELSE m.outcome
                  END,
        year    = COALESCE(m.year, NEW.year)
    WHERE m.film_id  = NEW.film_id
      AND m.award_id = NEW.award_id;

    -- A row was updated: it was a duplicate, so skip the insert
    IF FOUND THEN
        RETURN NULL;
    END IF;

    -- No existing row: insert normally
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_movie_awards_merge_duplicates
BEFORE INSERT ON movies.movie_awards
FOR EACH ROW
EXECUTE FUNCTION movies.merge_duplicate_movie_awards();

-- Skips rows whose film_id does not exist in movies.movies
-- (avoids foreign key errors during imports)
CREATE OR REPLACE FUNCTION movies.reject_unknown_film()
RETURNS TRIGGER AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM movies.movies mv
        WHERE mv.film_id = NEW.film_id
    ) THEN
        RAISE WARNING 'Ligne ignorée dans % : film_id % absent de movies',
                      TG_TABLE_NAME, NEW.film_id;
        RETURN NULL;  -- skip this row, no error
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_movie_awards_check_film
BEFORE INSERT ON movies.movie_awards
FOR EACH ROW
EXECUTE FUNCTION movies.reject_unknown_film();

CREATE TRIGGER trg_movie_cast_check_film
BEFORE INSERT ON movies.movie_cast
FOR EACH ROW
EXECUTE FUNCTION movies.reject_unknown_film();

CREATE TRIGGER trg_movie_genres_check_film
BEFORE INSERT ON movies.movie_genres
FOR EACH ROW
EXECUTE FUNCTION movies.reject_unknown_film();

-- Pas de doublons dans la table casting
CREATE OR REPLACE FUNCTION movies.reject_duplicate_casting()
RETURNS TRIGGER AS $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM movies.casting c
        WHERE c.person_id = NEW.person_id
    ) THEN
        RAISE WARNING 'Ligne ignorée : personne déjà présente (person_id = %, person = %)',
                      NEW.person_id, NEW.person;
        RETURN NULL;  
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_casting_no_duplicate
BEFORE INSERT ON movies.casting
FOR EACH ROW
EXECUTE FUNCTION movies.reject_duplicate_casting();

-- Cleans the genre name (removes a trailing "film") and skips duplicates
CREATE OR REPLACE FUNCTION movies.clean_and_reject_duplicate_genres()
RETURNS TRIGGER AS $$
BEGIN
    -- Remove the word "film" at the end of the name (case-insensitive), then trim
    NEW.genre := TRIM(REGEXP_REPLACE(NEW.genre, '\s+film$', '', 'i'));

    -- Skip duplicates (same genre_id OR same cleaned name, ignoring case)
    IF EXISTS (
        SELECT 1
        FROM movies.genres g
        WHERE g.genre_id = NEW.genre_id
           OR LOWER(g.genre) = LOWER(NEW.genre)
    ) THEN
        RAISE WARNING 'Ligne ignorée : genre déjà présent (genre_id = %, genre = %)',
                      NEW.genre_id, NEW.genre;
        RETURN NULL;  -- skip this row, no error
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_genres_clean_no_duplicate
BEFORE INSERT ON movies.genres
FOR EACH ROW
EXECUTE FUNCTION movies.clean_and_reject_duplicate_genres();
