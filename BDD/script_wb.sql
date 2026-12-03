WbImport  -file=movies.csv
          -schema=movies
          -delimiter=','
          -table=movies
          -header=true
          -quotechar='"'
          -fileColumns=film_id, title, original_title, release_date ,release_year ,runtime_min ,$wb_skip$,$wb_skip$,$wb_skip$,$wb_skip$,$wb_skip$,directors ,countries ,original_languages ,$wb_skip$,$wb_skip$,production_companies ,distributors ,$wb_skip$, $wb_skip$, budget_usd ,box_office_usd ,$wb_skip$,$wb_skip$,oscar_wins ,oscar_nominations ,$wb_skip$,$wb_skip$,imdb_id ,tmdb_id
          ;
          
WbImport  -file=movie_awards.csv
          -schema=movies
          -delimiter=','
          -table=awards
          -header=true
          -quotechar='"'
          -fileColumns=$wb_skip$, $wb_skip$, award_id, award, $wb_skip$
          ;
          
WbImport  -file=movie_awards.csv
          -schema=movies
          -delimiter=','
          -table=movie_awards
          -header=true
          -quotechar='"'
          -fileColumns=film_id, outcome, award_id, $wb_skip$, year
          ;
          
WbImport  -file=movie_cast.csv
          -schema=movies
          -delimiter=','
          -table=casting
          -header=true
          -quotechar='"'
          -fileColumns=$wb_skip$, person_id, person, $wb_skip$
          ;
          
WbImport  -file=movie_cast.csv
          -schema=movies
          -delimiter=','
          -table=movie_cast
          -header=true
          -quotechar='"'
          -fileColumns=film_id, person_id, $wb_skip$, $wb_skip$
          ;

WbImport  -file=movie_genres.csv
          -schema=movies
          -delimiter=','
          -table=genres
          -header=true
          -quotechar='"'
          -fileColumns=$wb_skip$, genre_id, genre
          ;
          
WbImport  -file=movie_genres.csv
          -schema=movies
          -delimiter=','
          -table=movie_genres
          -header=true
          -quotechar='"'
          -fileColumns=film_id, genre_id, $wb_skip$
          ;
