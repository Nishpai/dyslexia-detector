export interface ClassificationResult {
  classification: "low_risk" | "medium_risk" | "high_risk" | "inconclusive";
  confidence: number;
  indicators: string[];
  summary: string;
  recommendation: string;
}
