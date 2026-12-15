from typing import Optional
from contextlib import asynccontextmanager

from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .database import engine, Base, get_db, SessionLocal
from .models import Base, Team, Player, PlayerAttributes, Tactic, Watchlist
from .seed import seed_database, SUBATTRIBUTE_KEYS
from .analytics import compute_zscore_similarity, compute_tactical_fit, analyze_squad_gaps
from .charts import generate_main_radar, generate_subattributes_chart
from .pdf_export import build_scouting_pdf

POSITION_GROUPS = {
    "ALL": None,
    "FW": ["ST"],
    "WING": ["LW", "RW"],
    "MID": ["CAM", "CM", "CDM"],
    "DEF": ["CB", "LB", "RB"],
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Creăm tabelele și populăm baza de date la pornire
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(title="Global Player Scout & Tactical Hub API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def serialize_player(p: Player, tactics: list[Tactic] | None = None) -> dict:
    subattrs = {k: getattr(p.attributes, k) for k in SUBATTRIBUTE_KEYS}
    data = {
        "id": p.id,
        "name": p.name,
        "age": p.age,
        "nationality": p.nationality,
        "position": p.position,
        "market_value_eur_m": p.market_value_eur_m,
        "team": p.team.name,
        "league": p.team.league,
        "main_categories": p.attributes.to_main_categories(),
        "subattributes": subattrs,
    }
    if tactics:
        data["tactical_fits"] = [
            {
                "tactic_id": t.id,
                "tactic_name": t.name,
                "description": t.description,
                "fit_percent": compute_tactical_fit(p, t),
            }
            for t in tactics
        ]
    return data


class SquadGapRequest(BaseModel):
    player_ids: list[int]
    tactic_id: int


class WatchlistAddRequest(BaseModel):
    player_id: int
    notes: str = "Țintă prioritară"


@app.get("/api/players")
def list_players(db: Session = Depends(get_db)):
    players = db.query(Player).all()
    tactics = db.query(Tactic).all()
    return [serialize_player(p, tactics) for p in players]


@app.get("/api/tactics")
def list_tactics(db: Session = Depends(get_db)):
    tactics = db.query(Tactic).all()
    return [{"id": t.id, "name": t.name, "description": t.description} for t in tactics]


@app.get("/api/scout/{player_id}")
def scout_player(
    player_id: int,
    position: str = Query(default="ALL"),
    tactic_id: Optional[int] = Query(default=None),
    compare_with_id: Optional[int] = Query(default=None),
    min_budget: Optional[float] = Query(default=None),
    max_budget: Optional[float] = Query(default=None),
    min_age: Optional[int] = Query(default=None),
    max_age: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    target = db.query(Player).filter(Player.id == player_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Jucătorul nu a fost găsit.")

    all_players = db.query(Player).all()
    tactics = db.query(Tactic).all()
    selected_tactic = (
        db.query(Tactic).filter(Tactic.id == tactic_id).first()
        if tactic_id
        else (tactics[0] if tactics else None)
    )

    candidates = [p for p in all_players if p.id != target.id]

    allowed_positions = POSITION_GROUPS.get(position.upper())
    if allowed_positions:
        candidates = [p for p in candidates if p.position.upper() in allowed_positions]
    elif position and position.upper() != "ALL":
        candidates = [p for p in candidates if p.position.upper() == position.upper()]

    if min_budget is not None and min_budget > 0:
        candidates = [p for p in candidates if p.market_value_eur_m >= min_budget]
    if max_budget is not None and max_budget > 0:
        candidates = [p for p in candidates if p.market_value_eur_m <= max_budget]
    if min_age is not None and min_age > 0:
        candidates = [p for p in candidates if p.age >= min_age]
    if max_age is not None and max_age > 0:
        candidates = [p for p in candidates if p.age <= max_age]

    matches = compute_zscore_similarity(target, candidates, all_players)

    formatted_matches = []
    for m in matches[:6]:
        p_serialized = serialize_player(m["player"])
        tac_score = compute_tactical_fit(m["player"], selected_tactic) if selected_tactic else None
        formatted_matches.append({
            "player": p_serialized,
            "similarity_percent": m["similarity_percent"],
            "selected_tactic_fit": tac_score,
        })

    compared_with = matches[0]["player"] if matches else None
    main_radar = generate_main_radar(target, compared_with) if compared_with else None
    sub_chart = generate_subattributes_chart(target, compared_with) if compared_with else None

    return {
        "target": serialize_player(target, tactics),
        "compared_with": serialize_player(compared_with) if compared_with else None,
        "matches": formatted_matches,
        "main_radar_base64": main_radar,
        "subattributes_chart_base64": sub_chart,
    }


@app.get("/api/compare/{player1_id}/{player2_id}")
def compare_players(player1_id: int, player2_id: int, db: Session = Depends(get_db)):
    p1 = db.query(Player).filter(Player.id == player1_id).first()
    p2 = db.query(Player).filter(Player.id == player2_id).first()
    if not p1 or not p2:
        raise HTTPException(status_code=404, detail="Jucător inexistent")

    return {
        "target": serialize_player(p1),
        "compared_with": serialize_player(p2),
        "main_radar_base64": generate_main_radar(p1, p2),
        "subattributes_chart_base64": generate_subattributes_chart(p1, p2),
    }


@app.post("/api/squad-gap")
def squad_gap_analysis(payload: SquadGapRequest, db: Session = Depends(get_db)):
    if len(payload.player_ids) < 2:
        raise HTTPException(status_code=400, detail="Selectează cel puțin 2 jucători în lot pentru analiză.")

    all_players = db.query(Player).all()
    squad = [p for p in all_players if p.id in payload.player_ids]
    tactic = db.query(Tactic).filter(Tactic.id == payload.tactic_id).first()

    if not tactic or len(squad) < 2:
        raise HTTPException(status_code=404, detail="Tactică sau jucători invalizi.")

    report = analyze_squad_gaps(squad, all_players, tactic)
    report["recommended_signings"] = [
        {
            "player": serialize_player(rec["player"]),
            "tactical_fit": rec["tactical_fit"],
            "weakness_coverage": rec["weakness_coverage"],
            "impact_score": rec["impact_score"],
        }
        for rec in report["recommended_signings"]
    ]
    return report


@app.get("/api/watchlist")
def get_watchlist(db: Session = Depends(get_db)):
    entries = db.query(Watchlist).all()
    return [
        {
            "id": e.id,
            "notes": e.notes,
            "player": serialize_player(e.player),
        }
        for e in entries
    ]


@app.post("/api/watchlist")
def add_watchlist(payload: WatchlistAddRequest, db: Session = Depends(get_db)):
    existing = db.query(Watchlist).filter(Watchlist.player_id == payload.player_id).first()
    if existing:
        return {"message": "Jucătorul este deja în watchlist."}
    entry = Watchlist(player_id=payload.player_id, notes=payload.notes)
    db.add(entry)
    db.commit()
    return {"message": "Adăugat în watchlist."}


@app.delete("/api/watchlist/{player_id}")
def delete_watchlist(player_id: int, db: Session = Depends(get_db)):
    entry = db.query(Watchlist).filter(Watchlist.player_id == player_id).first()
    if entry:
        db.delete(entry)
        db.commit()
    return {"message": "Șters din watchlist."}

# --- CRUD JUCĂTORI & WATCHLIST NOTES ---

class PlayerCreateRequest(BaseModel):
    name: str
    age: int
    nationality: str
    position: str
    market_value_eur_m: float
    team_name: str
    league: str = "Custom League"
    country: str = "International"
    subattributes: dict[str, int]


class WatchlistNoteUpdate(BaseModel):
    notes: str


@app.post("/api/players")
def create_player(payload: PlayerCreateRequest, db: Session = Depends(get_db)):
    # Caută echipa sau o creează automat dacă nu există
    team = db.query(Team).filter(Team.name.ilike(payload.team_name.strip())).first()
    if not team:
        team = Team(
            name=payload.team_name.strip(),
            league=payload.league.strip() or "Custom League",
            country=payload.country.strip() or "International",
        )
        db.add(team)
        db.flush()

    new_player = Player(
        name=payload.name.strip(),
        age=payload.age,
        nationality=payload.nationality.strip(),
        position=payload.position.strip().upper(),
        market_value_eur_m=payload.market_value_eur_m,
        team_id=team.id,
    )
    db.add(new_player)
    db.flush()

    attr_values = {
        key: max(1, min(99, int(payload.subattributes.get(key, 75))))
        for key in SUBATTRIBUTE_KEYS
    }
    player_attrs = PlayerAttributes(player_id=new_player.id, **attr_values)
    db.add(player_attrs)
    db.commit()
    db.refresh(new_player)

    tactics = db.query(Tactic).all()
    return serialize_player(new_player, tactics)


@app.delete("/api/players/{player_id}")
def delete_player(player_id: int, db: Session = Depends(get_db)):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Jucătorul nu a fost găsit.")

    db.query(Watchlist).filter(Watchlist.player_id == player_id).delete()
    if player.attributes:
        db.delete(player.attributes)
    db.delete(player)
    db.commit()
    return {"status": "deleted", "player_id": player_id}


@app.patch("/api/watchlist/{player_id}")
def update_watchlist_note(player_id: int, payload: WatchlistNoteUpdate, db: Session = Depends(get_db)):
    entry = db.query(Watchlist).filter(Watchlist.player_id == player_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Jucătorul nu este în Watchlist.")

    entry.notes = payload.notes.strip()
    db.commit()
    return {"status": "updated", "player_id": player_id, "notes": entry.notes}


@app.get("/api/export-pdf/{player_id}")
def export_player_pdf(player_id: int, db: Session = Depends(get_db)):
    all_players = db.query(Player).all()
    tactics = db.query(Tactic).all()
    target = next((p for p in all_players if p.id == player_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Jucătorul nu a fost găsit")

    candidates = [p for p in all_players if p.id != player_id]
    matches = compute_zscore_similarity(target, candidates, all_players)
    tactical_fits = [
        {
            "tactic_name": t.name,
            "description": t.description,
            "fit_percent": compute_tactical_fit(target, t),
        }
        for t in tactics
    ]
    radar_b64 = generate_main_radar(target, matches[0]["player"]) if matches else ""
    pdf_bytes = build_scouting_pdf(target, tactical_fits, matches, radar_b64)

    filename = f"Scouting_Report_{target.name.replace(' ', '_')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )