import io
import base64
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .models import Player


def generate_main_radar(p1: Player, p2: Player) -> str:
    """Generează graficul Radar pe cele 6 categorii principale (Base64 PNG)."""
    cat1 = p1.attributes.to_main_categories()
    cat2 = p2.attributes.to_main_categories()

    labels = list(cat1.keys())
    stats1 = list(cat1.values())
    stats2 = list(cat2.values())

    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]
    stats1 += stats1[:1]
    stats2 += stats2[:1]

    fig, ax = plt.subplots(figsize=(5, 5), subplot_kw=dict(polar=True))

    ax.plot(angles, stats1, color='#2563eb', linewidth=2.2, label=p1.name)
    ax.fill(angles, stats1, color='#2563eb', alpha=0.25)

    ax.plot(angles, stats2, color='#dc2626', linewidth=2.2, label=p2.name)
    ax.fill(angles, stats2, color='#dc2626', alpha=0.25)

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.degrees(angles[:-1]), labels, fontsize=9, fontweight='bold')
    ax.set_ylim(0, 100)
    plt.legend(loc='upper right', bbox_to_anchor=(1.32, 1.12), fontsize=8.5)
    plt.title(f"Profil General: {p1.name} vs {p2.name}", size=10.5, pad=20, fontweight='bold')

    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=120)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def generate_subattributes_chart(p1: Player, p2: Player) -> str:
    """Generează un grafic comparativ orizontal pe toate cele 18 sub-atribute."""
    labels = [
        "Acceleration", "Sprint Speed", "Agility",
        "Finishing", "Shot Power", "Long Shots",
        "Vision", "Short Passing", "Long Passing",
        "Ball Control", "Dribbling", "Composure",
        "Interceptions", "Standing Tackle", "Def. Awareness",
        "Stamina", "Strength", "Aggression"
    ]
    v1 = p1.attributes.to_subattribute_vector()
    v2 = p2.attributes.to_subattribute_vector()

    y = np.arange(len(labels))
    height = 0.36

    fig, ax = plt.subplots(figsize=(6.5, 6.2))
    ax.barh(y - height / 2, v1, height, label=p1.name, color='#2563eb', alpha=0.9)
    ax.barh(y + height / 2, v2, height, label=p2.name, color='#dc2626', alpha=0.9)

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 105)
    ax.set_xlabel("Scor Atribut (0 - 100)", fontsize=9)
    ax.set_title(f"Comparație Sub-atribute (18D): {p1.name} vs {p2.name}", fontsize=10, fontweight='bold')
    ax.grid(axis='x', linestyle='--', alpha=0.4)
    ax.legend(loc='lower right', fontsize=8.5)

    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=120)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')