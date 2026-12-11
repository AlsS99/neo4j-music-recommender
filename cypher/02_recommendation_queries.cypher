// ============================================================
// QUERIES DE RECOMENDAÇÃO
// ============================================================

// Q1. Filtragem colaborativa ponderada
// "Quem ouve o que eu ouço também ouviu..." (peso = afinidade x plays)
MATCH (me:User {name:'Ana Silva'})-[:LISTENED]->(s:Song)<-[:LISTENED]-(o:User)
WHERE me <> o
WITH me, o, count(s) AS em_comum
WHERE em_comum >= 2
MATCH (o)-[l:LISTENED]->(rec:Song)
WHERE NOT (me)-[:LISTENED]->(rec)
RETURN rec.title AS recomendacao, count(DISTINCT o) AS usuarios,
       sum(em_comum * l.times) AS pontuacao
ORDER BY pontuacao DESC LIMIT 10;

// Q2. Por gêneros favoritos (peso = soma de plays)
MATCH (me:User {name:'Ana Silva'})-[l:LISTENED]->(:Song)-[:BELONGS_TO]->(g:Genre)
WITH me, g, sum(l.times) AS peso
ORDER BY peso DESC LIMIT 3
MATCH (g)<-[:BELONGS_TO]-(rec:Song)
WHERE NOT (me)-[:LISTENED]->(rec)
RETURN rec.title, g.name AS genero, peso
ORDER BY peso DESC LIMIT 10;

// Q3. Músicas novas de artistas que eu sigo
MATCH (me:User {name:'Ana Silva'})-[:FOLLOWS]->(a:Artist)-[:PERFORMS]->(rec:Song)
WHERE NOT (me)-[:LISTENED]->(rec)
RETURN a.name AS artista, rec.title AS musica;

// Q4. Recomendação social: o que quem eu sigo curtiu
MATCH (me:User {name:'Ana Silva'})-[:FOLLOWS]->(amigo:User)-[:LIKED]->(rec:Song)
WHERE NOT (me)-[:LISTENED]->(rec)
RETURN rec.title, count(DISTINCT amigo) AS curtidas, collect(amigo.name) AS quem
ORDER BY curtidas DESC LIMIT 10;

// Q5. HÍBRIDA: combina 3 sinais e explica o motivo
MATCH (me:User {name:'Ana Silva'})
CALL (me) {
  MATCH (me)-[:LISTENED]->(:Song)<-[:LISTENED]-(o:User)-[:LISTENED]->(rec:Song)
  WHERE o <> me AND NOT (me)-[:LISTENED]->(rec)
  RETURN rec, count(DISTINCT o) * 1.0 AS pontos, 'ouvintes parecidos' AS motivo
  UNION ALL
  MATCH (me)-[:FOLLOWS]->(:Artist)-[:PERFORMS]->(rec:Song)
  WHERE NOT (me)-[:LISTENED]->(rec)
  RETURN rec, 5.0 AS pontos, 'artista seguido' AS motivo
  UNION ALL
  MATCH (me)-[:FOLLOWS]->(:User)-[:LIKED]->(rec:Song)
  WHERE NOT (me)-[:LISTENED]->(rec)
  RETURN rec, 3.0 AS pontos, 'amigo curtiu' AS motivo
}
RETURN rec.title AS musica, sum(pontos) AS score, collect(DISTINCT motivo) AS motivos
ORDER BY score DESC LIMIT 10;

// Q6. Artistas para descobrir (ouvintes parecidos escutam, eu ainda não sigo)
MATCH (me:User {name:'Ana Silva'})-[:LISTENED]->(:Song)<-[:LISTENED]-(o:User)
WHERE o <> me
WITH me, collect(DISTINCT o) AS parecidos
UNWIND parecidos AS o
MATCH (o)-[:LISTENED]->(:Song)<-[:PERFORMS]-(a:Artist)
WHERE NOT (me)-[:FOLLOWS]->(a)
RETURN a.name AS artista, count(DISTINCT o) AS ouvintes_parecidos
ORDER BY ouvintes_parecidos DESC LIMIT 10;

// Q7. Explorar gêneros novos (ouvintes parecidos curtem, eu nunca ouvi)
MATCH (me:User {name:'Ana Silva'})-[:LISTENED]->(:Song)<-[:LISTENED]-(o:User)
WHERE o <> me
WITH me, collect(DISTINCT o) AS parecidos
UNWIND parecidos AS o
MATCH (o)-[:LISTENED]->(:Song)-[:BELONGS_TO]->(g:Genre)
WHERE NOT (me)-[:LISTENED]->(:Song)-[:BELONGS_TO]->(g)
RETURN g.name AS genero_novo, count(DISTINCT o) AS ouvintes
ORDER BY ouvintes DESC;

// Q8. Em alta nos últimos 30 dias
MATCH (:User)-[l:LISTENED]->(s:Song)
WHERE l.last_played >= date() - duration('P30D')
RETURN s.title AS musica, count(*) AS ouvintes, sum(l.times) AS plays
ORDER BY ouvintes DESC, plays DESC LIMIT 10;

// Q9. Top 3 músicas por país
MATCH (u:User)-[l:LISTENED]->(s:Song)
WITH u.country AS pais, s, sum(l.times) AS plays
ORDER BY pais, plays DESC
WITH pais, collect({musica: s.title, plays: plays})[0..3] AS top3
RETURN pais, top3;

// Q10. Usuários parecidos em Cypher (Jaccard manual)
MATCH (me:User {name:'Ana Silva'})-[:LISTENED]->(s:Song)
WITH me, collect(s) AS minhas
MATCH (o:User)-[:LISTENED]->(s2:Song) WHERE o <> me
WITH me, minhas, o, collect(s2) AS dele
WITH o, size([x IN minhas WHERE x IN dele]) AS inter, size(minhas) + size(dele) AS soma
WITH o, inter, soma - inter AS uniao
RETURN o.name AS usuario, round(1.0 * inter / uniao, 3) AS jaccard
ORDER BY jaccard DESC LIMIT 10;
