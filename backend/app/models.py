from sqlalchemy import Column, Integer, String, Float, ForeignKey, JSON, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from .database import Base


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    league = Column(String(100), nullable=False)
    country = Column(String(60), nullable=False)

    players = relationship("Player", back_populates="team")


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    age = Column(Integer, nullable=False)
    nationality = Column(String(60), nullable=False)
    position = Column(String(10), nullable=False, index=True)  # ST, LW, RW, CAM, CM, CDM, CB, LB, RB
    market_value_eur_m = Column(Float, nullable=False)         # Valoare de piață în milioane EUR
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)

    team = relationship("Team", back_populates="players")
    attributes = relationship("PlayerAttributes", back_populates="player", uselist=False, cascade="all, delete-orphan")
    watchlist_entry = relationship("Watchlist", back_populates="player", uselist=False, cascade="all, delete-orphan")


class PlayerAttributes(Base):
    __tablename__ = "player_attributes"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), unique=True, nullable=False)

    # 1. Pace (3 sub-atribute)
    acceleration = Column(Integer, nullable=False)
    sprint_speed = Column(Integer, nullable=False)
    agility = Column(Integer, nullable=False)

    # 2. Shooting (3 sub-atribute)
    finishing = Column(Integer, nullable=False)
    shot_power = Column(Integer, nullable=False)
    long_shots = Column(Integer, nullable=False)

    # 3. Passing (3 sub-atribute)
    vision = Column(Integer, nullable=False)
    short_passing = Column(Integer, nullable=False)
    long_passing = Column(Integer, nullable=False)

    # 4. Dribbling (3 sub-atribute)
    ball_control = Column(Integer, nullable=False)
    dribbling_skill = Column(Integer, nullable=False)
    composure = Column(Integer, nullable=False)

    # 5. Defending (3 sub-atribute)
    interceptions = Column(Integer, nullable=False)
    standing_tackle = Column(Integer, nullable=False)
    defensive_awareness = Column(Integer, nullable=False)

    # 6. Physical (3 sub-atribute)
    stamina = Column(Integer, nullable=False)
    strength = Column(Integer, nullable=False)
    aggression = Column(Integer, nullable=False)

    player = relationship("Player", back_populates="attributes")

    def to_subattribute_vector(self) -> list[float]:
        """Returnează vectorul complet de 18 sub-atribute pentru Cosine Similarity și Tactical Fit."""
        return [
            self.acceleration, self.sprint_speed, self.agility,
            self.finishing, self.shot_power, self.long_shots,
            self.vision, self.short_passing, self.long_passing,
            self.ball_control, self.dribbling_skill, self.composure,
            self.interceptions, self.standing_tackle, self.defensive_awareness,
            self.stamina, self.strength, self.aggression,
        ]

    def to_main_categories(self) -> dict[str, float]:
        """Calculează cele 6 categorii principale ca medie a sub-atributelor."""
        return {
            "Pace": round((self.acceleration + self.sprint_speed + self.agility) / 3, 1),
            "Shooting": round((self.finishing + self.shot_power + self.long_shots) / 3, 1),
            "Passing": round((self.vision + self.short_passing + self.long_passing) / 3, 1),
            "Dribbling": round((self.ball_control + self.dribbling_skill + self.composure) / 3, 1),
            "Defending": round((self.interceptions + self.standing_tackle + self.defensive_awareness) / 3, 1),
            "Physical": round((self.stamina + self.strength + self.aggression) / 3, 1),
        }


class Tactic(Base):
    __tablename__ = "tactics"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    description = Column(String(300), nullable=False)
    # Dicționar cu ponderile (0.0 - 1.0) pe cele 18 sub-atribute
    weights = Column(JSON, nullable=False)


class Watchlist(Base):
    __tablename__ = "watchlist"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), unique=True, nullable=False)
    notes = Column(String(250), default="Țintă de scouting")
    added_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    player = relationship("Player", back_populates="watchlist_entry")