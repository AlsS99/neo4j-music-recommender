"""Converte os CSVs de data/ em scripts Cypher com os dados embutidos (UNWIND).
Útil quando você ainda não publicou o repo no GitHub: basta copiar e colar no Aura.
Uso: python scripts/make_inline_cypher.py"""
import csv, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA, OUT = os.path.join(ROOT, "data"), os.path.join(ROOT, "cypher", "load_inline")
os.makedirs(OUT, exist_ok=True)

def rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))

def s(v):  # string literal
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'

def unwind(items):
    return "UNWIND [\n" + ",\n".join("  " + i for i in items) + "\n] AS row\n"

def save(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(text)
    print(name, len(text) // 1024, "KB")

# --- 10: usuários, artistas, músicas ---
t = "// Passo 1: usuários, artistas e músicas (3 comandos; se o editor reclamar, rode um por vez)\n\n"
t += unwind(f'{{id:{r["id"]},name:{s(r["name"])},country:{s(r["country"])}}}' for r in rows("users.csv"))
t += "MERGE (u:User {id: row.id})\nSET u.name = row.name, u.country = row.country;\n\n"
t += unwind(f'{{id:{r["id"]},name:{s(r["name"])}}}' for r in rows("artists.csv"))
t += "MERGE (a:Artist {id: row.id})\nSET a.name = row.name;\n\n"
t += unwind(f'{{id:{r["id"]},title:{s(r["title"])},year:{r["year"]},dur:{r["duration"]},artist:{r["artist_id"]},genre:{s(r["genre"])}}}' for r in rows("songs.csv"))
t += ("MERGE (s:Song {id: row.id})\nSET s.title = row.title, s.year = row.year, s.duration = row.dur\n"
      "WITH s, row\nMATCH (a:Artist {id: row.artist})\nMERGE (a)-[:PERFORMS]->(s)\n"
      "MERGE (g:Genre {name: row.genre})\nMERGE (s)-[:BELONGS_TO]->(g);\n")
save("10_users_artists_songs.cypher", t)

# --- 11: escutas em 4 partes ---
L = rows("listens.csv"); n = -(-len(L) // 4)
for i in range(4):
    chunk = L[i * n:(i + 1) * n]
    t = f"// Passo 2.{i+1}/4: escutas (linhas {i*n+1} a {i*n+len(chunk)})\n\n"
    t += unwind(f'{{u:{r["user_id"]},s:{r["song_id"]},t:{r["times"]},d:{s(r["last_played"])}}}' for r in chunk)
    t += ("MATCH (u:User {id: row.u}), (s:Song {id: row.s})\nMERGE (u)-[l:LISTENED]->(s)\n"
          "SET l.times = row.t, l.last_played = date(row.d);\n")
    save(f"11_listens_{i+1}.cypher", t)

# --- 12: curtidas e follows ---
t = "// Passo 3: curtidas e follows (3 comandos; se o editor reclamar, rode um por vez)\n\n"
t += unwind(f'{{u:{r["user_id"]},s:{r["song_id"]},d:{s(r["liked_at"])}}}' for r in rows("likes.csv"))
t += "MATCH (u:User {id: row.u}), (s:Song {id: row.s})\nMERGE (u)-[l:LIKED]->(s)\nSET l.at = date(row.d);\n\n"
t += unwind(f'{{u:{r["user_id"]},a:{r["artist_id"]},d:{s(r["since"])}}}' for r in rows("follows_artist.csv"))
t += "MATCH (u:User {id: row.u}), (a:Artist {id: row.a})\nMERGE (u)-[f:FOLLOWS]->(a)\nSET f.since = date(row.d);\n\n"
t += unwind(f'{{u:{r["user_id"]},v:{r["followed_id"]},d:{s(r["since"])}}}' for r in rows("follows_user.csv"))
t += "MATCH (u:User {id: row.u}), (v:User {id: row.v})\nMERGE (u)-[f:FOLLOWS]->(v)\nSET f.since = date(row.d);\n"
save("12_likes_and_follows.cypher", t)
