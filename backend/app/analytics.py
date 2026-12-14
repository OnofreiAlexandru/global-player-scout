import numpy as np
from .models import Player, Tactic
from .seed import SUBATTRIBUTE_KEYS


def compute_zscore_similarity(target: Player, candidates: list[Player], all_players: list[Player]) -> list[dict]:
    """Calculează Cosine Similarity normalizat Z-score pe toate cele 18 sub-atribute."""
    all_matrix = np.array([p.attributes.to_subattribute_vector() for p in all_players], dtype=float)
    mean = np.mean(all_matrix, axis=0)
    std = np.std(all_matrix, axis=0) + 1e-8

    target_vec = (np.array(target.attributes.to_subattribute_vector(), dtype=float) - mean) / std
    target_norm = np.linalg.norm(target_vec)

    results = []
    for p in candidates:
        if p.id == target.id:
            continue
        cand_vec = (np.array(p.attributes.to_subattribute_vector(), dtype=float) - mean) / std
        cand_norm = np.linalg.norm(cand_vec)
        if target_norm == 0 or cand_norm == 0:
            raw_cos = 0.0
        else:
            raw_cos = float(np.dot(target_vec, cand_vec) / (target_norm * cand_norm))

        similarity_pct = round(((raw_cos + 1.0) / 2.0) * 100.0, 2)
        results.append({
            "player": p,
            "similarity_percent": similarity_pct
        })

    results.sort(key=lambda x: x["similarity_percent"], reverse=True)
    return results


def compute_tactical_fit(player: Player, tactic: Tactic) -> float:
    """Calculează gradul de potrivire (0-100%) al unui jucător pe o tactică dată."""
    vec = np.array(player.attributes.to_subattribute_vector(), dtype=float)
    weights = np.array([float(tactic.weights.get(k, 0.5)) for k in SUBATTRIBUTE_KEYS], dtype=float)

    weighted_score = float(np.dot(vec, weights) / np.sum(weights))
    return round(weighted_score, 2)


def analyze_squad_gaps(squad_players: list[Player], all_players: list[Player], tactic: Tactic) -> dict:
    """
    Analizează punctele slabe ale unui lot selectat raportat la o tactică
    și recomandă ținte de transfer care ridică cel mai mult nivelul echipei.
    """
    squad_ids = {p.id for p in squad_players}
    squad_matrix = np.array([p.attributes.to_subattribute_vector() for p in squad_players], dtype=float)
    squad_avg_vec = np.mean(squad_matrix, axis=0)

    weights = np.array([float(tactic.weights.get(k, 0.5)) for k in SUBATTRIBUTE_KEYS], dtype=float)

    # Identificăm deficitul ponderat: unde cerința tacticii este mare, dar media echipei e mică
    gaps = []
    for idx, key in enumerate(SUBATTRIBUTE_KEYS):
        avg_val = float(squad_avg_vec[idx])
        weight = float(weights[idx])
        # Deficitul crește când ponderea tactică e mare și valoarea echipei e sub 85
        deficit_score = round(weight * max(0.0, 90.0 - avg_val), 2)
        gaps.append({
            "attribute": key.replace("_", " ").title(),
            "key": key,
            "squad_average": round(avg_val, 1),
            "tactical_weight": weight,
            "deficit_score": deficit_score,
        })

    gaps.sort(key=lambda x: x["deficit_score"], reverse=True)
    top_weaknesses = gaps[:3]
    weak_indices = [SUBATTRIBUTE_KEYS.index(w["key"]) for w in top_weaknesses]

    # Evaluăm jucătorii din afara lotului după cât de bine acoperă aceste 3 slăbiciuni + tactical fit
    recommendations = []
    for candidate in all_players:
        if candidate.id in squad_ids:
            continue
        cand_vec = candidate.attributes.to_subattribute_vector()
        weakness_coverage = float(np.mean([cand_vec[i] for i in weak_indices]))
        tac_fit = compute_tactical_fit(candidate, tactic)
        combined_impact = round(0.6 * weakness_coverage + 0.4 * tac_fit, 2)

        recommendations.append({
            "player": candidate,
            "tactical_fit": tac_fit,
            "weakness_coverage": round(weakness_coverage, 1),
            "impact_score": combined_impact,
        })

    recommendations.sort(key=lambda x: x["impact_score"], reverse=True)

    current_squad_fit = round(float(np.mean([compute_tactical_fit(p, tactic) for p in squad_players])), 2)

    return {
        "tactic": {"id": tactic.id, "name": tactic.name, "description": tactic.description},
        "current_squad_tactical_fit": current_squad_fit,
        "weaknesses": top_weaknesses,
        "recommended_signings": recommendations[:4],
    }