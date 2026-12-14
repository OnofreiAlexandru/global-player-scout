import {
  Player,
  Tactic,
  ScoutResponse,
  CompareResponse,
  SquadGapReport,
  WatchlistEntry,
} from "./types";

const API_BASE = "http://127.0.0.1:8000/api";

export const api = {

  async createPlayer(payload: {
    name: string;
    age: number;
    nationality: string;
    position: string;
    market_value_eur_m: number;
    team_name: string;
    league: string;
    subattributes: Record<string, number>;
  }): Promise<Player> {
    const res = await fetch(`${API_BASE}/players`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      throw new Error("Eroare la crearea jucătorului.");
    }
    return res.json();
  },

  async deletePlayer(playerId: number): Promise<void> {
    const res = await fetch(`${API_BASE}/players/${playerId}`, { method: "DELETE" });
    if (!res.ok) {
      throw new Error("Eroare la ștergerea jucătorului.");
    }
  },

  async updateWatchlistNote(playerId: number, notes: string): Promise<void> {
    const res = await fetch(`${API_BASE}/watchlist/${playerId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes }),
    });
    if (!res.ok) {
      throw new Error("Eroare la salvarea notiței.");
    }
  },
  
  async getPlayers(): Promise<Player[]> {
    const res = await fetch(`${API_BASE}/players`);
    return res.json();
  },

  async getTactics(): Promise<Tactic[]> {
    const res = await fetch(`${API_BASE}/tactics`);
    return res.json();
  },

  async scoutPlayer(playerId: number, group: string, tacticId?: number): Promise<ScoutResponse> {
    const params = new URLSearchParams({ group });
    if (tacticId) params.append("tactic_id", String(tacticId));
    const res = await fetch(`${API_BASE}/scout/${playerId}?${params.toString()}`);
    return res.json();
  },

  async comparePlayers(p1Id: number, p2Id: number): Promise<CompareResponse> {
    const res = await fetch(`${API_BASE}/compare/${p1Id}/${p2Id}`);
    return res.json();
  },

  async analyzeSquadGap(playerIds: number[], tacticId: number): Promise<SquadGapReport> {
    const res = await fetch(`${API_BASE}/squad-gap`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ player_ids: playerIds, tactic_id: tacticId }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Eroare la analiza lotului.");
    }
    return res.json();
  },

  async getWatchlist(): Promise<WatchlistEntry[]> {
    const res = await fetch(`${API_BASE}/watchlist`);
    return res.json();
  },

  async addToWatchlist(playerId: number): Promise<void> {
    await fetch(`${API_BASE}/watchlist`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ player_id: playerId }),
    });
  },

  async removeFromWatchlist(playerId: number): Promise<void> {
    await fetch(`${API_BASE}/watchlist/${playerId}`, { method: "DELETE" });
  },

  getPdfDownloadUrl(playerId: number): string {
    return `${API_BASE}/export-pdf/${playerId}`;
  },
};