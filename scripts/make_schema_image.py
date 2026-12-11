"""Desenha o modelo do grafo em images/schema.png (alternativa ao Arrows.app)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images", "schema.png")
fig, ax = plt.subplots(figsize=(11, 6.6)); ax.set_xlim(0, 11); ax.set_ylim(0.6, 7.2); ax.axis("off")
R = .72
N = {"User": (2, 3.3, "#4C8BF5", ["id, name, country", "communityId*"]),
     "Song": (6.3, 3.3, "#F5A623", ["id, title, year,", "duration, pagerank*"]),
     "Artist": (6.3, 5.5, "#7ED321", ["id, name"]),
     "Genre": (9.8, 3.3, "#BD10E0", ["name"])}
for k, (x, y, c, props) in N.items():
    ax.add_patch(Circle((x, y), R, color=c, alpha=.92, zorder=3))
    ax.text(x, y, k, ha="center", va="center", color="white", weight="bold", fontsize=12, zorder=4)
    if k == "Artist":
        ax.text(x + R + .15, y - .1, "\n".join(props), ha="left", va="center", fontsize=8.5, color="#333")
    else:
        ax.text(x, y - R - .12, "\n".join(props), ha="center", va="top", fontsize=8.5, color="#333")

def arrow(a, b, label, rad, lx, ly, color="#444"):
    (x1, y1, *_), (x2, y2, *_) = N[a], N[b]
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>",
                 mutation_scale=16, lw=1.6, color=color, shrinkA=R * 44, shrinkB=R * 44, zorder=2))
    ax.text(lx, ly, label, ha="center", va="center", fontsize=8.5, color=color,
            bbox=dict(fc="white", ec="none", alpha=.9, pad=1.5))

arrow("User", "Song", "LISTENED {times, last_played}", -.28, 4.15, 4.12)
arrow("User", "Song", "LIKED {at}", .28, 4.15, 2.25)
arrow("User", "Artist", "FOLLOWS {since}", -.2, 3.0, 5.05)
arrow("Artist", "Song", "PERFORMS", 0, 6.3, 4.5)
arrow("Song", "Genre", "BELONGS_TO", 0, 8.05, 3.55)

def loop(name, label, dx, dy, lx, ly):
    x, y = N[name][0], N[name][1]
    ax.add_patch(FancyArrowPatch((x - .35 + dx, y + R + dy), (x + .35 + dx, y + R + dy),
                 connectionstyle="arc3,rad=-2.2", arrowstyle="-|>", mutation_scale=14, lw=1.4, color="#444", zorder=2))
    ax.text(lx, ly, label, ha="center", va="center", fontsize=8.5, color="#444")

loop("User", "FOLLOWS {since}\nSIMILAR_TO {score}*", 0, -.02, 1.5, 5.15)
ax.add_patch(FancyArrowPatch((N["Artist"][0] - .35, N["Artist"][1] + R), (N["Artist"][0] + .35, N["Artist"][1] + R),
             connectionstyle="arc3,rad=-2.2", arrowstyle="-|>", mutation_scale=14, lw=1.4, color="#444", zorder=2))
ax.text(6.3, 6.75, "SIMILAR_ARTIST {score}*", ha="center", fontsize=8.5, color="#444")
ax.text(.2, .8, "* criado pelo Graph Data Science (PageRank, Node Similarity, Louvain)", fontsize=9, style="italic", color="#555")
ax.set_title("Modelo do grafo: recomendador de músicas", fontsize=14, weight="bold", pad=8)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
fig.savefig(OUT, dpi=140, bbox_inches="tight", facecolor="white")
