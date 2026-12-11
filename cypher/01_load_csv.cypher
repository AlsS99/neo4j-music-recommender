// ============================================================
// CARGA VIA LOAD CSV (Aura exige URL pública: GitHub "raw")
// 1) Suba a pasta data/ para o seu GitHub.
// 2) Rode um bloco por vez, na ordem.
//
// Anatomia do LOAD CSV:
//   LOAD CSV WITH HEADERS FROM '<url>' AS row   -> lê linha a linha; row.coluna
//   Tudo chega como TEXTO: use toInteger(), date() etc.
//   MERGE = "cria se não existir" (evita duplicar ao rodar de novo)
// ============================================================

// ---- 1. Usuários ----
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/AlsS99/neo4j-music-recommender/main/data/users.csv' AS row
MERGE (u:User {id: toInteger(row.id)})
SET u.name = row.name, u.country = row.country;

// ---- 2. Artistas ----
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/AlsS99/neo4j-music-recommender/main/data/artists.csv' AS row
MERGE (a:Artist {id: toInteger(row.id)})
SET a.name = row.name;

// ---- 3. Músicas + artista (PERFORMS) + gênero (BELONGS_TO) ----
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/AlsS99/neo4j-music-recommender/main/data/songs.csv' AS row
MERGE (s:Song {id: toInteger(row.id)})
SET s.title = row.title, s.year = toInteger(row.year), s.duration = toInteger(row.duration)
WITH s, row
MATCH (a:Artist {id: toInteger(row.artist_id)})
MERGE (a)-[:PERFORMS]->(s)
MERGE (g:Genre {name: row.genre})
MERGE (s)-[:BELONGS_TO]->(g);

// ---- 4. Escutas (aresta com propriedades: times, last_played) ----
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/AlsS99/neo4j-music-recommender/main/data/listens.csv' AS row
MATCH (u:User {id: toInteger(row.user_id)})
MATCH (s:Song {id: toInteger(row.song_id)})
MERGE (u)-[l:LISTENED]->(s)
SET l.times = toInteger(row.times), l.last_played = date(row.last_played);

// ---- 5. Curtidas ----
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/AlsS99/neo4j-music-recommender/main/data/likes.csv' AS row
MATCH (u:User {id: toInteger(row.user_id)})
MATCH (s:Song {id: toInteger(row.song_id)})
MERGE (u)-[l:LIKED]->(s)
SET l.at = date(row.liked_at);

// ---- 6. Seguir artista ----
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/AlsS99/neo4j-music-recommender/main/data/follows_artist.csv' AS row
MATCH (u:User {id: toInteger(row.user_id)})
MATCH (a:Artist {id: toInteger(row.artist_id)})
MERGE (u)-[f:FOLLOWS]->(a)
SET f.since = date(row.since);

// ---- 7. Seguir usuário ----
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/AlsS99/neo4j-music-recommender/main/data/follows_user.csv' AS row
MATCH (u:User {id: toInteger(row.user_id)})
MATCH (v:User {id: toInteger(row.followed_id)})
MERGE (u)-[f:FOLLOWS]->(v)
SET f.since = date(row.since);

// ---- 8. Conferência (esperado: 80 User, 48 Artist, 180 Song, 12 Genre) ----
MATCH (n) RETURN labels(n)[0] AS tipo, count(*) AS qtd ORDER BY qtd DESC;
MATCH ()-[r]->() RETURN type(r) AS relacao, count(*) AS qtd ORDER BY qtd DESC;
