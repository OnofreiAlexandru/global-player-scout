from sqlalchemy.orm import Session
from .models import Team, Player, PlayerAttributes, Tactic

SUBATTRIBUTE_KEYS = [
    "acceleration", "sprint_speed", "agility",
    "finishing", "shot_power", "long_shots",
    "vision", "short_passing", "long_passing",
    "ball_control", "dribbling_skill", "composure",
    "interceptions", "standing_tackle", "defensive_awareness",
    "stamina", "strength", "aggression",
]

TACTICS_DATA = [
    {
        "name": "Gegenpressing",
        "description": "Presing avansat imediat după pierderea mingii, intensitate fizică ridicată și tranziție agresivă.",
        "weights": {
            "acceleration": 0.9, "sprint_speed": 0.8, "agility": 0.7,
            "finishing": 0.6, "shot_power": 0.5, "long_shots": 0.4,
            "vision": 0.7, "short_passing": 0.8, "long_passing": 0.5,
            "ball_control": 0.7, "dribbling_skill": 0.6, "composure": 0.7,
            "interceptions": 1.0, "standing_tackle": 0.9, "defensive_awareness": 0.8,
            "stamina": 1.0, "strength": 0.8, "aggression": 1.0,
        },
    },
    {
        "name": "Possession / Tiki-Taka",
        "description": "Construcție elaborată prin pase scurte, control excelent în spații restrânse și viziune de joc.",
        "weights": {
            "acceleration": 0.6, "sprint_speed": 0.5, "agility": 0.9,
            "finishing": 0.6, "shot_power": 0.5, "long_shots": 0.6,
            "vision": 1.0, "short_passing": 1.0, "long_passing": 0.9,
            "ball_control": 1.0, "dribbling_skill": 0.9, "composure": 1.0,
            "interceptions": 0.6, "standing_tackle": 0.5, "defensive_awareness": 0.6,
            "stamina": 0.7, "strength": 0.4, "aggression": 0.4,
        },
    },
    {
        "name": "Counter-Attack",
        "description": "Apărare compactă urmată de verticalizări rapide și explozie pe spații deschise.",
        "weights": {
            "acceleration": 1.0, "sprint_speed": 1.0, "agility": 0.8,
            "finishing": 0.9, "shot_power": 0.8, "long_shots": 0.7,
            "vision": 0.8, "short_passing": 0.7, "long_passing": 0.9,
            "ball_control": 0.8, "dribbling_skill": 0.9, "composure": 0.8,
            "interceptions": 0.7, "standing_tackle": 0.6, "defensive_awareness": 0.6,
            "stamina": 0.8, "strength": 0.7, "aggression": 0.6,
        },
    },
    {
        "name": "Low Block / Defensive",
        "description": "Organizare defensivă joasă, dueluri fizice câștigate, interceptări și degajări sigure.",
        "weights": {
            "acceleration": 0.5, "sprint_speed": 0.6, "agility": 0.4,
            "finishing": 0.3, "shot_power": 0.4, "long_shots": 0.3,
            "vision": 0.5, "short_passing": 0.6, "long_passing": 0.7,
            "ball_control": 0.5, "dribbling_skill": 0.4, "composure": 0.8,
            "interceptions": 1.0, "standing_tackle": 1.0, "defensive_awareness": 1.0,
            "stamina": 0.8, "strength": 1.0, "aggression": 0.9,
        },
    },
]

TEAMS_DATA = [
    {"name": "Manchester City", "league": "Premier League", "country": "England"},
    {"name": "Real Madrid", "league": "La Liga", "country": "Spain"},
    {"name": "FC Barcelona", "league": "La Liga", "country": "Spain"},
    {"name": "Arsenal", "league": "Premier League", "country": "England"},
    {"name": "Liverpool", "league": "Premier League", "country": "England"},
    {"name": "Bayern München", "league": "Bundesliga", "country": "Germany"},
    {"name": "Atlético Madrid", "league": "La Liga", "country": "Spain"},
    {"name": "Newcastle United", "league": "Premier League", "country": "England"},
    {"name": "PSG", "league": "Ligue 1", "country": "France"},
    {"name": "AC Milan", "league": "Serie A", "country": "Italy"},
]

# Ordinea celor 18 sub-atribute:
# [acc, spr, agi, fin, pow, lng_sh, vis, sh_pas, lng_pas, ctrl, drib, comp, intc, tack, def_aw, stam, str, aggr]
PLAYERS_DATA = [
    ("Erling Haaland", 25, "Norway", "ST", 180.0, "Manchester City", [84, 94, 78, 96, 94, 83, 68, 74, 56, 82, 78, 86, 42, 46, 44, 82, 93, 86]),
    ("Kylian Mbappé", 27, "France", "ST", 170.0, "Real Madrid", [97, 97, 93, 93, 90, 84, 83, 85, 72, 92, 93, 89, 38, 34, 36, 86, 77, 65]),
    ("Julián Álvarez", 26, "Argentina", "ST", 85.0, "Atlético Madrid", [86, 84, 88, 88, 85, 83, 82, 84, 76, 87, 86, 85, 58, 52, 54, 90, 74, 78]),
    ("Harry Kane", 32, "England", "ST", 90.0, "Bayern München", [66, 70, 69, 95, 93, 90, 89, 87, 86, 86, 81, 92, 46, 48, 50, 81, 86, 79]),
    ("Alexander Isak", 26, "Sweden", "ST", 80.0, "Newcastle United", [85, 86, 84, 87, 82, 79, 76, 78, 66, 86, 86, 84, 38, 40, 39, 78, 76, 68]),
    ("Lamine Yamal", 19, "Spain", "RW", 150.0, "FC Barcelona", [89, 85, 93, 80, 76, 82, 86, 84, 78, 91, 92, 85, 30, 26, 28, 74, 55, 52]),
    ("Vinícius Júnior", 25, "Brazil", "LW", 180.0, "Real Madrid", [96, 95, 95, 87, 82, 78, 82, 83, 75, 91, 94, 82, 28, 30, 29, 85, 65, 74]),
    ("Bukayo Saka", 24, "England", "RW", 140.0, "Arsenal", [87, 84, 89, 84, 82, 81, 84, 85, 78, 89, 88, 86, 62, 58, 60, 86, 68, 66]),
    ("Anthony Gordon", 25, "England", "LW", 65.0, "Newcastle United", [92, 91, 88, 80, 78, 76, 78, 79, 72, 84, 85, 79, 52, 46, 48, 88, 68, 76]),
    ("Pedri González", 23, "Spain", "CM", 100.0, "FC Barcelona", [80, 76, 90, 72, 70, 74, 91, 92, 87, 93, 90, 90, 74, 68, 70, 85, 62, 60]),
    ("Jude Bellingham", 22, "England", "CAM", 180.0, "Real Madrid", [81, 80, 84, 88, 85, 84, 87, 88, 82, 89, 88, 90, 80, 78, 77, 92, 82, 84]),
    ("Rodri", 29, "Spain", "CDM", 120.0, "Manchester City", [65, 68, 72, 76, 86, 84, 88, 92, 91, 89, 82, 93, 89, 87, 88, 90, 86, 84]),
    ("Martin Ødegaard", 27, "Norway", "CAM", 110.0, "Arsenal", [79, 76, 87, 81, 79, 84, 93, 91, 86, 91, 89, 89, 70, 64, 67, 89, 62, 64]),
    ("Declan Rice", 27, "England", "CDM", 120.0, "Arsenal", [74, 76, 75, 70, 78, 76, 82, 87, 84, 82, 78, 86, 88, 86, 86, 93, 85, 84]),
    ("William Saliba", 25, "France", "CB", 85.0, "Arsenal", [80, 84, 74, 42, 62, 40, 70, 81, 76, 78, 72, 86, 89, 90, 89, 84, 87, 82]),
    ("Virgil van Dijk", 34, "Netherlands", "CB", 30.0, "Liverpool", [74, 81, 68, 56, 78, 62, 72, 82, 84, 79, 70, 90, 90, 89, 91, 80, 93, 85]),
    ("Achraf Hakimi", 27, "Morocco", "RB", 65.0, "PSG", [93, 94, 88, 75, 79, 74, 79, 82, 77, 83, 83, 80, 78, 77, 75, 91, 74, 78]),
    ("Theo Hernández", 28, "France", "LB", 60.0, "AC Milan", [94, 95, 86, 76, 84, 76, 77, 80, 76, 83, 84, 80, 78, 79, 77, 90, 83, 85]),
    ("Trent Alexander-Arnold", 27, "England", "RB", 75.0, "Liverpool", [78, 79, 78, 72, 82, 84, 92, 90, 94, 87, 81, 86, 77, 75, 73, 85, 70, 72]),
    ("Federico Valverde", 27, "Uruguay", "CM", 130.0, "Real Madrid", [88, 90, 83, 82, 91, 89, 84, 87, 86, 86, 84, 86, 83, 81, 82, 95, 82, 84]),
]


def seed_database(db: Session):
    # Dacă baza de date are deja date, nu duplicăm
    if db.query(Player).count() > 0:
        return

    team_map = {}
    for t_data in TEAMS_DATA:
        team = Team(**t_data)
        db.add(team)
        db.flush()
        team_map[t_data["name"]] = team.id

    for t_data in TACTICS_DATA:
        db.add(Tactic(**t_data))

    for name, age, nat, pos, val, team_name, stats_list in PLAYERS_DATA:
        player = Player(
            name=name,
            age=age,
            nationality=nat,
            position=pos,
            market_value_eur_m=val,
            team_id=team_map[team_name],
        )
        db.add(player)
        db.flush()

        attr_dict = dict(zip(SUBATTRIBUTE_KEYS, stats_list))
        db.add(PlayerAttributes(player_id=player.id, **attr_dict))

    db.commit()