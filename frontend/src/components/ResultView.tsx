import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import type { ClassificationResult } from "@/types";
import { AlertCircle, CheckCircle, HelpCircle, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";

const LABELS: Record<ClassificationResult["classification"], { label: string; icon: typeof AlertCircle; className: string }> = {
  low_risk: {
    label: "Low risk",
    icon: CheckCircle,
    className: "text-green-600",
  },
  medium_risk: {
    label: "Medium risk",
    icon: AlertTriangle,
    className: "text-amber-600",
  },
  high_risk: {
    label: "Higher risk",
    icon: AlertCircle,
    className: "text-orange-600",
  },
  inconclusive: {
    label: "Inconclusive",
    icon: HelpCircle,
    className: "text-muted-foreground",
  },
};

interface ResultViewProps {
  result: ClassificationResult;
  onReset: () => void;
}

export function ResultView({ result, onReset }: ResultViewProps) {
  const { label, icon: Icon, className } = LABELS[result.classification];
  const confidencePct = Math.round(result.confidence * 100);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <div>
          <CardTitle>Result</CardTitle>
          <CardDescription>Screening result — not a medical diagnosis</CardDescription>
        </div>
        <Button variant="outline" size="sm" onClick={onReset}>
          New analysis
        </Button>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center gap-3">
          <Icon className={cn("h-8 w-8", className)} />
          <div>
            <p className="font-semibold">{label}</p>
            <p className="text-sm text-muted-foreground">Confidence: {confidencePct}%</p>
          </div>
        </div>
        <p className="text-sm">{result.summary}</p>
        {result.indicators.length > 0 && (
          <div>
            <p className="mb-2 text-sm font-medium">Indicators</p>
            <ul className="list-inside list-disc space-y-1 text-sm text-muted-foreground">
              {result.indicators.map((ind, i) => (
                <li key={i}>{ind}</li>
              ))}
            </ul>
          </div>
        )}
        <div className="rounded-md bg-muted p-3">
          <p className="text-sm font-medium">Recommendation</p>
          <p className="mt-1 text-sm text-muted-foreground">{result.recommendation}</p>
        </div>
      </CardContent>
    </Card>
  );
}
