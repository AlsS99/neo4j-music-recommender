// ============================================================
// GDS SÓ COM CYPHER, direto no editor de queries do Aura (sem Python)
// Rode UM comando por vez, na ordem. Cada bloco termina em ;
// ============================================================

// ---- PASSO 1: criar a sessão de análise (computador temporário) ----
// Anote o valor de "sessionId" no resultado. Rode de novo até status = Ready.
CALL gds.session.getOrCreate('musica', '2GB', duration({minutes: 30}))
YIELD id AS sessionId, name, status
RETURN sessionId, name, status;

// ---- PASSO 2: copiar o grafo "quem ouviu o quê" para a sessão ----
MATCH (u:User)-[l:LISTENED]->(s:Song)
RETURN gds.graph.project('listens', u, s,
  { sourceNodeLabels: labels(u), targetNodeLabels: labels(s),
    relationshipType: type(l), relationshipProperties: l { .times } },
  { sessionId: 'sessionID' }) AS grafo;

// ---- PASSO 3: PAGERANK (músicas mais importantes) ----
CALL gds.pageRank.write('listens',
  { writeProperty: 'pagerank', relationshipWeightProperty: 'times', maxIterations: 30 })
YIELD nodePropertiesWritten, ranIterations
RETURN nodePropertiesWritten, ranIterations;

// ---- PASSO 4: SIMILARIDADE entre usuários (cria relações SIMILAR_TO) ----
CALL gds.nodeSimilarity.write('listens',
  { topK: 5, similarityCutoff: 0.1, writeRelationshipType: 'SIMILAR_TO', writeProperty: 'score' })
YIELD nodesCompared, relationshipsWritten
RETURN nodesCompared, relationshipsWritten;

// ---- PASSO 5: grafo Artista <- Usuário (quem ouve cada artista) ----
MATCH (u:User)-[:LISTENED]->(:Song)<-[:PERFORMS]-(a:Artist)
WITH DISTINCT a, u
RETURN gds.graph.project('artists', a, u,
  { sourceNodeLabels: labels(a), targetNodeLabels: labels(u), relationshipType: 'LISTENED_BY' },
  { sessionId: 'sessionID' }) AS grafo;

// ---- PASSO 6: SIMILARIDADE entre artistas (cria SIMILAR_ARTIST) ----
CALL gds.nodeSimilarity.write('artists',
  { topK: 4, similarityCutoff: 0.1, writeRelationshipType: 'SIMILAR_ARTIST', writeProperty: 'score' })
YIELD nodesCompared, relationshipsWritten
RETURN nodesCompared, relationshipsWritten;

// ---- PASSO 7: grafo de similaridade entre usuários (não direcionado) ----
MATCH (a:User)-[s:SIMILAR_TO]->(b:User)
RETURN gds.graph.project('user_sim', a, b,
  { sourceNodeLabels: labels(a), targetNodeLabels: labels(b),
    relationshipType: 'SIMILAR_TO', relationshipProperties: s { .score } },
  { sessionId: 'sessionID', undirectedRelationshipTypes: ['SIMILAR_TO'] }) AS grafo;

// ---- PASSO 8: COMUNIDADES (Louvain) ----
CALL gds.louvain.write('user_sim',
  { writeProperty: 'communityId', relationshipWeightProperty: 'score' })
YIELD communityCount, modularity
RETURN communityCount, modularity;
// (Se o passo 7 reclamar de "undirected", use no lugar do Louvain:)
// CALL gds.labelPropagation.write('user_sim', { writeProperty: 'communityId', relationshipWeightProperty: 'score' })
// YIELD communityCount RETURN communityCount;

// ---- PASSO 9: conferir (Cypher normal, já no seu banco) ----
MATCH (s:Song) WHERE s.pagerank IS NOT NULL RETURN s.title, s.pagerank ORDER BY s.pagerank DESC LIMIT 5;
MATCH ()-[r:SIMILAR_TO]->() RETURN count(r) AS similar_to;
MATCH ()-[r:SIMILAR_ARTIST]->() RETURN count(r) AS similar_artist;
MATCH (u:User) RETURN u.communityId AS comunidade, count(*) AS usuarios ORDER BY usuarios DESC;

// ---- PASSO 10: limpar (os resultados já estão salvos no banco) ----
CALL gds.session.list() YIELD id, name, status RETURN id, name, status;
// copie o "name" completo e rode:
// CALL gds.session.delete('NOME DO SESSAO') YIELD deleted RETURN deleted;
// (se esquecer, a sessão se apaga sozinha após 30 min de inatividade)
