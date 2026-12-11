# 🎵 Recomendador de Músicas com Grafos (Neo4j AuraDB + GDS)

Sistema de recomendação musical modelado como **grafo de propriedades** no Neo4j.
Usuários, músicas, artistas e gêneros são nós; escutar, curtir e seguir são relações com propriedades.
Consultas **Cypher** geram recomendações e o **Graph Data Science (Aura Graph Analytics)** calcula
PageRank, similaridade e comunidades de gosto musical, tudo no **AuraDB Free**, sem instalar nada.

> Projeto do desafio de banco de dados em grafos da DIO + Neo4j.

## Sumário
[Contexto](#contexto) · [Por que grafos](#por-que-grafos) · [Modelo](#modelo-do-grafo) · [Dataset](#dataset) ·
[Como executar](#como-executar) · [Queries de negócio](#queries-de-negócio) · [GDS](#graph-data-science) ·
[Evidências](#evidências-visuais) · [Troubleshooting](#troubleshooting) · [Estrutura](#estrutura-do-repositório)

## Contexto
**Desafio:** desenvolver um sistema de recomendação de músicas que usa grafos para identificar padrões de escuta
e sugerir novas faixas. O sistema deve:
- representar usuários, músicas, artistas e gêneros como nós;
- representar interações (escutar, curtir, seguir) como relações com propriedades;
- usar Cypher para gerar recomendações personalizadas a partir das conexões do grafo.

Além do pedido, o projeto usa **GDS** para PageRank, similaridade, comunidades e análise de caminhos.

## Por que grafos?
Recomendar é percorrer conexões: *"quem ouviu o que eu ouvi também ouviu o quê?"*, *"o que quem eu sigo curtiu?"*,
*"como duas tribos musicais se conectam?"*. Em SQL isso vira vários `JOIN`s encadeados; em grafo é um padrão de uma linha
(`(eu)-[:LISTENED]->(:Song)<-[:LISTENED]-(outro)`). Os algoritmos de grafo (PageRank, Louvain, Node Similarity)
também rodam direto sobre essa estrutura, sem exportar dados para outra ferramenta.

## Modelo do grafo
![Modelo do grafo](images/schema.png)

```
(:User {id, name, country, communityId*})
(:Song {id, title, year, duration, pagerank*})
(:Artist {id, name})
(:Genre {name})

(User)-[:LISTENED {times, last_played}]->(Song)
(User)-[:LIKED {at}]->(Song)
(User)-[:FOLLOWS {since}]->(Artist)
(User)-[:FOLLOWS {since}]->(User)
(Artist)-[:PERFORMS]->(Song)
(Song)-[:BELONGS_TO]->(Genre)

* criado pelo GDS:
(User)-[:SIMILAR_TO {score}]-(User)
(Artist)-[:SIMILAR_ARTIST {score}]->(Artist)
```

## Dataset
Dados **sintéticos**, gerados por `scripts/generate_data.py` (seed fixa, reproduzível). Estão em [`data/`](data/):

| Arquivo | Conteúdo | Linhas |
|---|---|---|
| `users.csv` | id, name, country | 80 |
| `artists.csv` | id, name | 48 |
| `songs.csv` | id, title, year, artist_id, genre, duration | 180 |
| `listens.csv` | user_id, song_id, times, last_played | 2.071 |
| `likes.csv` | user_id, song_id, liked_at | 463 |
| `follows_artist.csv` | user_id, artist_id, since | 375 |
| `follows_user.csv` | user_id, followed_id, since | 332 |

Há 12 gêneros e 5 "perfis de gosto" embutidos (ex.: MPB/Bossa Nova/Jazz; Funk/Hip Hop/Eletrônica), além de 8 usuários
"ponte" que misturam dois perfis. Assim as comunidades e os caminhos entre elas têm estrutura real para descobrir.

## Como executar
Tudo roda no **Neo4j AuraDB Free** pelo editor de consultas (aba *Query*). Nada para instalar.

### 1. Criar o banco
[console.neo4j.io](https://console.neo4j.io) → **Create instance → AuraDB Free**. Guarde usuário e senha (aparecem uma vez) e
espere o status ficar **Running**. Clique em **Open/Query** e entre.

### 2. Constraints
Rode [`cypher/00_constraints.cypher`](cypher/00_constraints.cypher) (unicidade dos IDs e `MERGE` mais rápido).

### 3. Carregar os dados (escolha uma opção)
**Opção A, `LOAD CSV` (recomendada, é o que o desafio pede).** O Aura só lê URLs públicas, então use os links *raw* deste repositório.
Em [`cypher/01_load_csv.cypher`](cypher/01_load_csv.cypher), troque `SEU_USUARIO` pelo usuário do GitHub que hospeda o
repositório e rode um bloco por vez. O arquivo explica cada linha do `LOAD CSV`.

**Opção B, sem GitHub.** Em [`cypher/load_inline/`](cypher/load_inline/) os dados já estão embutidos no Cypher (`UNWIND`).
Copie e cole, na ordem: `10_users_artists_songs` → `11_listens_1..4` → `12_likes_and_follows`.

Conferência (esperado: Song 180, User 80, Artist 48, Genre 12):
```cypher
MATCH (n) RETURN labels(n)[0] AS tipo, count(*) AS quantidade ORDER BY quantidade DESC;
MATCH ()-[r]->() RETURN type(r) AS relacao, count(*) AS quantidade ORDER BY quantidade DESC;
```

### 4. Ver o grafo
```cypher
MATCH (u:User {name:'Ana Silva'})-[r:LISTENED]->(s:Song)-[:BELONGS_TO]->(g:Genre)
RETURN u, r, s, g LIMIT 40;
```
Mude para a visualização em grafo. O esquema pode ser exibido com `CALL db.schema.visualization();`.

### 5. Recomendações em Cypher
Rode as queries de [`cypher/02_recommendation_queries.cypher`](cypher/02_recommendation_queries.cypher), uma por vez
(troque `'Ana Silva'` por qualquer usuário).

### 6. Graph Data Science
Siga [`cypher/03_gds_aura_console.cypher`](cypher/03_gds_aura_console.cypher), um comando por vez: cria uma sessão do
**Aura Graph Analytics** (gratuita no Free: 1 sessão por vez, até 2 GB), copia o grafo para ela, roda os algoritmos e
**grava os resultados no banco** (`pagerank`, `SIMILAR_TO`, `SIMILAR_ARTIST`, `communityId`).
Depois, rode [`cypher/04_gds_results_and_paths.cypher`](cypher/04_gds_results_and_paths.cypher), que é Cypher normal e não precisa de sessão.

> Alternativa opcional via Python: [`extras/gds_aura.py`](extras/gds_aura.py) (veja `extras/.env.example`).

## Queries de negócio
Perguntas que o grafo responde (as queries completas estão nos arquivos indicados):

| # | Pergunta de negócio | Onde |
|---|---|---|
| Q1 | Que músicas ouvem quem tem gosto parecido com o meu? (filtragem colaborativa ponderada) | `02` Q1 |
| Q2 | Que músicas dos meus gêneros favoritos eu ainda não ouvi? | `02` Q2 |
| Q3 | Há músicas novas de artistas que eu sigo? | `02` Q3 |
| Q4 | O que as pessoas que eu sigo curtiram? | `02` Q4 |
| Q5 | **Recomendação híbrida** combinando 3 sinais, com o motivo de cada sugestão | `02` Q5 |
| Q6 | Que artistas devo conhecer? | `02` Q6 |
| Q7 | Que gêneros novos posso explorar? | `02` Q7 |
| Q8 | O que está em alta nos últimos 30 dias? | `02` Q8 |
| Q9 | Quais são as 3 mais ouvidas por país? | `02` Q9 |
| Q10 | Quem é parecido comigo? (Jaccard manual, para comparar com o GDS) | `02` Q10 |

Exemplo (Q1): quem ouviu o que a Ana ouviu também ouviu...
```cypher
MATCH (me:User {name:'Ana Silva'})-[:LISTENED]->(s:Song)<-[:LISTENED]-(o:User)
WHERE me <> o
WITH me, o, count(s) AS em_comum
WHERE em_comum >= 2
MATCH (o)-[l:LISTENED]->(rec:Song)
WHERE NOT (me)-[:LISTENED]->(rec)
RETURN rec.title AS recomendacao, count(DISTINCT o) AS usuarios,
       sum(em_comum * l.times) AS pontuacao
ORDER BY pontuacao DESC LIMIT 10;
```

## Graph Data Science
| Algoritmo | Pergunta de negócio | Resultado gravado |
|---|---|---|
| **PageRank** (ponderado por plays) | Quais músicas são as mais importantes da rede? | `Song.pagerank` |
| **Node Similarity** (Jaccard), usuários | Quem tem gosto parecido com o meu? | `(User)-[:SIMILAR_TO]-(User)` |
| **Node Similarity**, artistas | Que artistas têm o mesmo público? | `(Artist)-[:SIMILAR_ARTIST]->(Artist)` |
| **Louvain** | Quais são as "tribos" musicais? | `User.communityId` |
| **Caminhos** (`shortestPath`) | Como duas pessoas se conectam? Quem faz a ponte entre tribos? | consulta |

Consultas sobre os resultados em [`cypher/04_gds_results_and_paths.cypher`](cypher/04_gds_results_and_paths.cypher):
PageRank vs. plays (P1, P2), usuários e artistas parecidos (S1 a S3), perfil de cada comunidade e recomendação pela
comunidade (C1 a C4), e caminhos dentro de uma comunidade, entre comunidades e via músicas em comum (K1 a K6).

## Evidências visuais
> Os prints abaixo ficam em [`images/`](images/LEIAME.md). Adicione cada arquivo com o nome indicado antes de publicar.

| | |
|---|---|
| ![Grafo da Ana](images/grafo_ana.png) | ![Recomendação colaborativa](images/recomendacao_colaborativa.png) |
| ![Recomendação híbrida](images/recomendacao_hibrida.png) | ![PageRank](images/page_rank.png) |
| ![Comunidades](images/comunidade_id.png) | ![Caminho entre comunidades](images/caminho_comunidades.png) |

## Troubleshooting
Problemas comuns neste tipo de projeto e como resolver:

| Problema | Causa e solução |
|---|---|
| `LOAD CSV` não encontra o arquivo | No Aura só funciona URL pública. Abra o link *raw* no navegador para testar; o repositório precisa ser público. |
| Nós duplicados | `CREATE` em vez de `MERGE`, ou constraints não criadas. Rode `00_constraints` e use `MERGE`. |
| Números virando texto | `LOAD CSV` lê tudo como string. Use `toInteger()` e `date()`. |
| Query retorna vazio | Nome com grafia diferente (`'Ana Silva'` ≠ `'ana silva'`). Confira com `MATCH (u:User) RETURN u.name LIMIT 10`. |
| Colar o script grande falha | Rode um comando por vez, selecionando só o trecho até o `;`. |
| A sessão GDS não cria | O Free permite 1 sessão por vez. Liste com `CALL gds.session.list()` e apague a anterior. |
| Louvain reclama de grafo direcionado | Projete com `undirectedRelationshipTypes` (já no script) ou use `labelPropagation`. |
| Instância pausada | O Free pausa por inatividade; clique em **Resume** no console. |
| Recomeçar do zero | `MATCH (n) DETACH DELETE n;` e recarregue. |

## Estrutura do repositório
```
neo4j-music-recommender/
├── cypher/
│   ├── load_inline/                  carga alternativa com dados embutidos
│   ├── 00_constraints.cypher
│   ├── 01_load_csv.cypher            carga via LOAD CSV (URLs raw)
│   ├── 02_recommendation_queries.cypher
│   ├── 03_gds_aura_console.cypher    GDS passo a passo no Aura
│   └── 04_gds_results_and_paths.cypher
├── data/                    CSVs do dataset
├── extras/                  alternativa em Python para o GDS
├── images/                  modelo e prints
├── scripts/                 gerador de dados, gerador do Cypher inline, desenho do modelo
└── README.md
```

## Ideias para evoluir
Similaridade ponderada por plays, embeddings (FastRP + kNN), decaimento temporal nas escutas, API ou front em Streamlit.

## Licença
MIT. Os dados são fictícios.
