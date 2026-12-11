// ============================================================
// QUERIES SOBRE OS RESULTADOS DO GDS (rode depois de cypher/03_gds_aura_console.cypher)
// O GDS gravou: Song.pagerank, User.communityId,
//               (User)-[:SIMILAR_TO {score}]-(User),
//               (Artist)-[:SIMILAR_ARTIST {score}]->(Artist)
// ============================================================

// ---------- PAGERANK ----------
// P1. Músicas mais importantes (pagerank) vs. mais tocadas (plays)
MATCH (s:Song)<-[l:LISTENED]-()
WITH s, sum(l.times) AS plays, count(*) AS ouvintes
RETURN s.title AS musica, round(s.pagerank, 4) AS pagerank, plays, ouvintes
ORDER BY pagerank DESC LIMIT 10;

// P2. Top música de cada gênero por pagerank
MATCH (s:Song)-[:BELONGS_TO]->(g:Genre)
WITH g, s ORDER BY s.pagerank DESC
RETURN g.name AS genero, collect(s.title)[0] AS top_musica
ORDER BY genero;

// ---------- SIMILARIDADE ----------
// S1. Usuários com gosto parecido
MATCH (:User {name:'Ana Silva'})-[s:SIMILAR_TO]-(o:User)
RETURN DISTINCT o.name AS usuario, o.communityId AS comunidade, round(s.score,3) AS similaridade
ORDER BY similaridade DESC;

// S2. Recomendar o que usuários parecidos ouviram (ponderado pela similaridade)
MATCH (me:User {name:'Ana Silva'})-[s:SIMILAR_TO]-(o:User)-[l:LISTENED]->(rec:Song)
WHERE NOT (me)-[:LISTENED]->(rec)
RETURN rec.title AS musica, round(sum(s.score * log(1 + l.times)), 3) AS score,
       count(DISTINCT o) AS usuarios_parecidos
ORDER BY score DESC LIMIT 10;

// S3. Artistas parecidos com um artista (troque o nome por um do seu dataset)
MATCH (a:Artist)-[:PERFORMS]->(:Song)<-[:LISTENED]-(:User {name:'Ana Silva'})
WITH a, count(*) AS vezes ORDER BY vezes DESC LIMIT 1
MATCH (a)-[s:SIMILAR_ARTIST]-(b:Artist)
RETURN a.name AS artista_base, b.name AS parecido, round(s.score,3) AS score
ORDER BY score DESC;

// ---------- COMUNIDADES ----------
// C1. Tamanho de cada comunidade
MATCH (u:User) RETURN u.communityId AS comunidade, count(*) AS usuarios ORDER BY usuarios DESC;

// C2. "Perfil" da comunidade: gêneros dominantes
MATCH (u:User)-[l:LISTENED]->(:Song)-[:BELONGS_TO]->(g:Genre)
WITH u.communityId AS comunidade, g.name AS genero, sum(l.times) AS plays
ORDER BY comunidade, plays DESC
RETURN comunidade, collect(genero + ' (' + plays + ')')[0..3] AS top_generos
ORDER BY comunidade;

// C3. Recomendar pela comunidade: mais tocadas na minha comunidade que eu não ouvi
MATCH (me:User {name:'Ana Silva'})
MATCH (o:User {communityId: me.communityId})-[l:LISTENED]->(rec:Song)
WHERE o <> me AND NOT (me)-[:LISTENED]->(rec)
RETURN rec.title AS musica, count(DISTINCT o) AS ouvintes_da_comunidade, sum(l.times) AS plays
ORDER BY ouvintes_da_comunidade DESC, plays DESC LIMIT 10;

// C4. Usuários "ponte": parecidos com gente de OUTRAS comunidades
MATCH (u:User)-[:SIMILAR_TO]-(o:User)
WHERE u.communityId <> o.communityId
RETURN u.name AS usuario, u.communityId AS sua_comunidade,
       collect(DISTINCT o.communityId) AS conecta_com, count(DISTINCT o) AS ligacoes
ORDER BY ligacoes DESC LIMIT 10;

// ---------- CAMINHOS ----------
// K1. Caminho mais longo (entre os menores) DENTRO da mesma comunidade,
//     passando só por gente da própria comunidade
MATCH (a:User {name:'Ana Silva'}), (b:User)
WHERE a <> b AND a.communityId = b.communityId
MATCH p = shortestPath((a)-[:SIMILAR_TO*..8]-(b))
WHERE all(n IN nodes(p) WHERE n.communityId = a.communityId)
RETURN p, length(p) AS saltos
ORDER BY saltos DESC LIMIT 1;

// K2. Caminho entre comunidades diferentes (quem faz a ponte?)
MATCH (a:User {name:'Ana Silva'}), (b:User)
WHERE a.communityId <> b.communityId
MATCH p = shortestPath((a)-[:SIMILAR_TO*..10]-(b))
RETURN p, [n IN nodes(p) | n.name + ' (c' + toString(n.communityId) + ')'] AS rota, length(p) AS saltos
ORDER BY saltos LIMIT 3;

// K3. Por que dois usuários são parecidos? Caminho via músicas em comum
MATCH (a:User {name:'Ana Silva'})-[s:SIMILAR_TO]-(b:User)
WITH a, b, s ORDER BY s.score DESC LIMIT 1
MATCH p = (a)-[:LISTENED]->(:Song)<-[:LISTENED]-(b)
RETURN p LIMIT 15;

// K4. Rede de gosto: vizinhança de 2 saltos de similaridade (bom para print)
MATCH p = (:User {name:'Ana Silva'})-[:SIMILAR_TO*1..2]-(:User)
RETURN p LIMIT 60;

// K5. Fluxo "amigo do amigo": do meu círculo social até músicas curtidas,
//     só por quem tem gosto parecido (rede social + similaridade)
MATCH (me:User {name:'Ana Silva'})-[:FOLLOWS*1..2]->(f:User)-[:LIKED]->(rec:Song)
WHERE (me)-[:SIMILAR_TO*1..2]-(f) AND NOT (me)-[:LISTENED]->(rec)
RETURN rec.title AS musica, count(DISTINCT f) AS pessoas
ORDER BY pessoas DESC LIMIT 10;

// K6. Visualização final: comunidade colorida (no Browser/Explore, estilize por communityId)
MATCH p = (u:User)-[:SIMILAR_TO]-(:User) RETURN p LIMIT 150;
