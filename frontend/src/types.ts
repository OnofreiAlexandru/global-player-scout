export interface TacticalFit {
  tactic_id: number;
  tactic_name: string;
  description: string;
  fit_percent: number;
}

export interface Player {
  id: number;
  name: string;
  age: number;
  nationality: string;
  position: string;
  market_value_eur_m: number;
  team: string;
  league: string;
  main_categories: Record<string, number>;
  subattributes: Record<string, number>;
  tactical_fits?: TacticalFit[];
}

export interface Tactic {
  id: number;
  name: string;
  description: string;
}

export interface ScoutMatch {
  player: Player;
  similarity_percent: number;
  selected_tactic_fit: number | null;
}

export interface ScoutResponse {
  target: Player;
  compared_with: Player | null;
  matches: ScoutMatch[];
  main_radar_base64: string | null;
  subattributes_chart_base64: string | null;
}

export interface CompareResponse {
  target: Player;
  compared_with: Player;
  main_radar_base64: string;
  subattributes_chart_base64: string;
}

export interface SquadGapWeakness {
  attribute: string;
  key: string;
  squad_average: number;
  tactical_weight: number;
  deficit_score: number;
}

export interface SquadGapRecommendation {
  player: Player;
  tactical_fit: number;
  weakness_coverage: number;
  impact_score: number;
}

export interface SquadGapReport {
  tactic: Tactic;
  current_squad_tactical_fit: number;
  weaknesses: SquadGapWeakness[];
  recommended_signings: SquadGapRecommendation[];
}

export interface WatchlistEntry {
  id: number;
  notes: string;
  player: Player;
}