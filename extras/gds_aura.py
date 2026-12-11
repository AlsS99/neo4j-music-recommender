"""
GDS no AuraDB Free via Aura Graph Analytics (sessão efêmera e gratuita no Free).

O que este script faz:
  1. PageRank        -> músicas mais "importantes" (grava `pagerank` nos nós)
  2. Node Similarity -> usuários parecidos (grava relação SIMILAR_TO)
                     -> artistas parecidos (grava relação SIMILAR_ARTIST)
  3. Louvain         -> comunidades de gosto musical (grava `communityId` nos User)
  4. Apaga a sessão no final (importante: o Free permite só 1 sessão por vez)

Alternativa opcional ao cypher/03 (mesmos algoritmos via Python).
Config: copie .env.example para .env (nesta pasta) e preencha. Rode: python extras/gds_aura.py
"""
import os
from datetime import timedelta

from dotenv import load_dotenv
from graphdatascience.session import (AuraAPICredentials, DbmsConnectionInfo,
                                      GdsSessions, SessionMemory)

load_dotenv()

sessions = GdsSessions(api_credentials=AuraAPICredentials(
    client_id=os.environ["AURA_CLIENT_ID"],
    client_secret=os.environ["AURA_CLIENT_SECRET"],
    project_id=os.environ.get("AURA_PROJECT_ID"),  # opcional se você só tem 1 projeto
))

gds = sessions.get_or_create(
    session_name="music-recommender",
    memory=SessionMemory.m_2GB,           # máximo do plano Free
    ttl=timedelta(minutes=30),
    db_connection=DbmsConnectionInfo(
        aura_instance_id=os.environ["AURA_INSTANCE_ID"],
        username=os.environ["NEO4J_USERNAME"],
        password=os.environ["NEO4J_PASSWORD"],
    ),
)
print("Sessão criada. Conectividade:", gds.verify_connectivity())


def show(title, cypher):
    print(f"\n=== {title} ===")
    print(gds.run_cypher(cypher).to_string(index=False))


def project(name, query, **kw):
    """Cria projeção remota (DB -> sessão). Se já existir, recria."""
    try:
        gds.graph.get(name).drop()
    except Exception:
        pass
    G, info = gds.graph.project(name, query, **kw)
    print(f"Grafo '{name}': {info['nodeCount']} nós, {info['relationshipCount']} relações")
    return G


try:
    # ------------------------------------------------------------------
    # Projeção 1: Usuário -[LISTENED {times}]-> Música
    # ------------------------------------------------------------------
    G_listen = project("listens", """
        MATCH (u:User)-[l:LISTENED]->(s:Song)
        RETURN gds.graph.project.remote(u, s, {
            sourceNodeLabels: labels(u),
            targetNodeLabels: labels(s),
            relationshipType: 'LISTENED',
            relationshipProperties: {times: l.times}
        })
    """)

    # 1) PAGERANK ponderado por nº de plays
    gds.pageRank.write(G_listen, writeProperty="pagerank",
                       relationshipWeightProperty="times", maxIterations=30)
    show("Top 10 músicas por PageRank", """
        MATCH (s:Song)<-[l:LISTENED]-()
        WITH s, sum(l.times) AS plays
        RETURN s.title AS musica, round(s.pagerank, 4) AS pagerank, plays
        ORDER BY pagerank DESC LIMIT 10""")

    # 2a) SIMILARIDADE de usuários (Jaccard sobre as músicas ouvidas)
    gds.nodeSimilarity.write(G_listen, topK=5, similarityCutoff=0.10,
                             writeRelationshipType="SIMILAR_TO", writeProperty="score")
    show("Usuários parecidos com Ana Silva", """
        MATCH (:User {name:'Ana Silva'})-[s:SIMILAR_TO]-(o:User)
        RETURN DISTINCT o.name AS usuario, round(s.score, 3) AS similaridade
        ORDER BY similaridade DESC LIMIT 10""")

    # ------------------------------------------------------------------
    # Projeção 2: Artista -[LISTENED_BY]-> Usuário (quem ouve o artista)
    # ------------------------------------------------------------------
    G_art = project("artists", """
        MATCH (u:User)-[:LISTENED]->(:Song)<-[:PERFORMS]-(a:Artist)
        WITH DISTINCT a, u
        RETURN gds.graph.project.remote(a, u, {
            sourceNodeLabels: labels(a),
            targetNodeLabels: labels(u),
            relationshipType: 'LISTENED_BY'
        })
    """)
    # 2b) SIMILARIDADE de artistas (públicos parecidos)
    gds.nodeSimilarity.write(G_art, topK=4, similarityCutoff=0.10,
                             writeRelationshipType="SIMILAR_ARTIST", writeProperty="score")
    show("Artistas parecidos (amostra)", """
        MATCH (a:Artist)-[s:SIMILAR_ARTIST]->(b:Artist)
        RETURN a.name AS artista, b.name AS parecido, round(s.score, 3) AS score
        ORDER BY score DESC LIMIT 10""")

    # ------------------------------------------------------------------
    # Projeção 3: grafo de similaridade User-User (não direcionado)
    # ------------------------------------------------------------------
    G_sim = project("user_similarity", """
        MATCH (a:User)-[s:SIMILAR_TO]->(b:User)
        RETURN gds.graph.project.remote(a, b, {
            sourceNodeLabels: labels(a),
            targetNodeLabels: labels(b),
            relationshipType: 'SIMILAR_TO',
            relationshipProperties: {score: s.score}
        })
    """, undirected_relationship_types=["SIMILAR_TO"])

    # 3) COMUNIDADES de gosto musical (Louvain)
    gds.louvain.write(G_sim, writeProperty="communityId", relationshipWeightProperty="score")
    show("Gêneros dominantes por comunidade", """
        MATCH (u:User)-[l:LISTENED]->(:Song)-[:BELONGS_TO]->(g:Genre)
        WITH u.communityId AS comunidade, g.name AS genero, sum(l.times) AS plays
        ORDER BY comunidade, plays DESC
        WITH comunidade, collect(genero + ' (' + plays + ')')[0..3] AS top_generos
        MATCH (m:User {communityId: comunidade})
        RETURN comunidade, count(m) AS usuarios, top_generos
        ORDER BY comunidade""")
finally:
    gds.delete()   # derruba a sessão (libera o slot do plano Free)
    gds.close()
    print("\nSessão encerrada.")
