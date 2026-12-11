"""Gera o dataset sintético (CSVs) do recomendador de músicas.
Uso: python scripts/generate_data.py
Há 5 'perfis de gosto' embutidos + alguns usuários 'ponte' que misturam dois perfis.
Assim, as comunidades que o GDS encontrar terão estrutura real."""
import csv, os, random
from datetime import date, timedelta

random.seed(42)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
os.makedirs(OUT, exist_ok=True)

PROFILES = {
    "A": ["MPB", "Bossa Nova", "Jazz"],
    "B": ["Rock", "Pop"],
    "C": ["Sertanejo", "Forró"],
    "D": ["Funk", "Hip Hop", "Eletrônica"],
    "E": ["Samba", "Pagode"],
}
GENRES = [g for gs in PROFILES.values() for g in gs]
YEARS = {"MPB": (1965, 2015), "Bossa Nova": (1958, 1975), "Jazz": (1955, 2020), "Rock": (1975, 2020),
         "Pop": (1990, 2026), "Sertanejo": (1985, 2026), "Forró": (1970, 2024), "Funk": (2000, 2026),
         "Hip Hop": (1995, 2026), "Eletrônica": (2000, 2026), "Samba": (1950, 2020), "Pagode": (1985, 2024)}

FIRST = ["Ana","Bruno","Carla","Diego","Elisa","Felipe","Gabriela","Henrique","Isabela","João","Karina","Lucas",
         "Mariana","Nicolas","Olívia","Pedro","Rafaela","Sérgio","Tatiana","Vinícius","Wesley","Yara","Zeca","Larissa"]
LAST = ["Silva","Costa","Souza","Lima","Alves","Rocha","Dias","Moraes","Teixeira","Barros","Pires","Nunes"]
A_FIRST = ["Lia","Caio","Nina","Davi","Maya","Theo","Lara","Otto","Vera","Hugo","Rita","Enzo","Sol","Iago","Alice","Dante",
           "Cora","Ravi","Luz","Nuno","Bia","Edu","Alma","Rui"]
A_LAST = ["Montenegro","Valente","Aragão","Peixoto","Vasconcelos","Bittencourt","Cavalcanti","Drummond","Falcão","Guedes",
          "Henriques","Iracema","Junqueira","Lacerda","Medeiros","Nogueira","Orlando","Prado","Queiroz","Rezende","Sampaio","Tavares","Uchoa","Vilar"]
NOUN = ["Noite","Mar","Saudade","Estrada","Chuva","Cidade","Sol","Vento","Rio","Coração","Sonho","Lua","Janela","Verão",
        "Tempestade","Horizonte","Segredo","Domingo","Fronteira","Memória","Farol","Jardim","Bairro","Festa","Caminho",
        "Aurora","Poeira","Ladeira","Folia","Maré"]
ADJ = ["Azul","Distante","Eterna","Quente","Perdida","Dourada","Silenciosa","Nova","Antiga","Louca","Branca","Livre",
       "Doce","Selvagem","Última","Infinita","Secreta","Clara","Escura","Rápida"]
COUNTRIES = ["BR"]*14 + ["PT"]*3 + ["AR"]*2 + ["US"]*1

def rdate(a, b):
    return a + timedelta(days=random.randint(0, (b - a).days))

def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)
    print(f"{name}: {len(rows)} linhas")

# ---------- artistas (4 por gênero) ----------
names = set()
while len(names) < len(GENRES) * 4:
    names.add(f"{random.choice(A_FIRST)} {random.choice(A_LAST)}")
names = sorted(names); random.shuffle(names)
artists, artists_by_genre = [], {g: [] for g in GENRES}
for i, g in enumerate(GENRES):
    for k in range(4):
        aid = 100 + len(artists)
        artists.append((aid, names[len(artists)]))
        artists_by_genre[g].append(aid)

# ---------- músicas (15 por gênero) ----------
titles, songs, songs_by_genre = set(), [], {g: [] for g in GENRES}
for g in GENRES:
    for _ in range(15):
        while True:
            t = random.choice([f"{random.choice(NOUN)} {random.choice(ADJ)}",
                               f"{random.choice(NOUN)} de {random.choice(NOUN)}",
                               f"Meu {random.choice(NOUN)}"])
            if t not in titles:
                titles.add(t); break
        sid = 1000 + len(songs)
        lo, hi = YEARS[g]
        songs.append((sid, t, random.randint(lo, hi), random.choice(artists_by_genre[g]), g, random.randint(150, 300)))
        songs_by_genre[g].append(sid)

# ---------- usuários ----------
N_USERS, N_BRIDGE = 80, 8
profile_keys = list(PROFILES)
fixed = [("Ana Silva","A"),("Bruno Costa","B"),("Carla Souza","C"),("Diego Lima","D"),("Elisa Alves","E")]
users, user_profile, used = [], {}, set()
for i in range(N_USERS):
    uid = i + 1
    if i < len(fixed):
        name, p = fixed[i]
    else:
        while True:
            name = f"{random.choice(FIRST)} {random.choice(LAST)}"
            if name not in used: break
        p = profile_keys[i % len(profile_keys)]
    used.add(name)
    second = None
    if i >= N_USERS - N_BRIDGE:  # usuários ponte
        second = random.choice([k for k in profile_keys if k != p])
    users.append((uid, name, random.choice(COUNTRIES)))
    user_profile[uid] = (p, second)

def genres_of(uid):
    p, s = user_profile[uid]
    return PROFILES[p], (PROFILES[s] if s else [])

# ---------- escutas, curtidas, follows ----------
D0, D1 = date(2026, 9, 1), date(2026, 12, 8)
listens, likes, f_art, f_usr = [], [], [], []
for uid, _, _ in users:
    main, sec = genres_of(uid)
    fav = random.choice(main)
    chosen = set()
    n = random.randint(18, 34)
    while len(chosen) < n:
        r = random.random()
        if sec:
            pool = main if r < .55 else sec if r < .85 else GENRES
        else:
            pool = ([fav] * 3 + main) if r < .85 else GENRES
        g = random.choice(pool)
        chosen.add(random.choice(songs_by_genre[g]))
    for sid in chosen:
        times = min(40, int(random.expovariate(1 / 8)) + 1)
        d = rdate(D0, D1)
        listens.append((uid, sid, times, d))
        if times >= 10 and random.random() < .7:
            likes.append((uid, sid, d))
    pool_art = [a for g in main + sec for a in artists_by_genre[g]]
    for a in random.sample(pool_art, random.randint(3, 6)):
        f_art.append((uid, a, rdate(date(2026, 6, 1), date(2026, 11, 30))))

def same_group(u, v):
    pu, su = user_profile[u]; pv, sv = user_profile[v]
    return bool({pu, su} & {pv, sv} - {None})
for uid, _, _ in users:
    targets = set()
    for _ in range(random.randint(3, 6)):
        if random.random() < .8:
            cands = [v for v, _, _ in users if v != uid and same_group(uid, v)]
        else:
            cands = [v for v, _, _ in users if v != uid]
        targets.add(random.choice(cands))
    for v in targets:
        f_usr.append((uid, v, rdate(date(2026, 6, 1), date(2026, 11, 30))))

write("users.csv", ["id","name","country"], users)
write("artists.csv", ["id","name"], artists)
write("songs.csv", ["id","title","year","artist_id","genre","duration"], songs)
write("listens.csv", ["user_id","song_id","times","last_played"], listens)
write("likes.csv", ["user_id","song_id","liked_at"], likes)
write("follows_artist.csv", ["user_id","artist_id","since"], f_art)
write("follows_user.csv", ["user_id","followed_id","since"], f_usr)
