export const RISK_ORDER = ["Low", "Moderate", "High", "Severe", "No Travel"];

export const RISK_COLORS = {
  Low: "#2e9e4f",
  Moderate: "#d4b106",
  High: "#e8730a",
  Severe: "#d6281e",
  "No Travel": "#6b0f9c",
};

export function riskColor(level) {
  return RISK_COLORS[level] ?? "#888888";
}

export function riskRank(level) {
  return RISK_ORDER.indexOf(level);
}
