// Rode UMA vez. Constraints garantem unicidade e aceleram o MERGE.
CREATE CONSTRAINT user_id   IF NOT EXISTS FOR (u:User)   REQUIRE u.id IS UNIQUE;
CREATE CONSTRAINT song_id   IF NOT EXISTS FOR (s:Song)   REQUIRE s.id IS UNIQUE;
CREATE CONSTRAINT artist_id IF NOT EXISTS FOR (a:Artist) REQUIRE a.id IS UNIQUE;
CREATE CONSTRAINT genre_nm  IF NOT EXISTS FOR (g:Genre)  REQUIRE g.name IS UNIQUE;
