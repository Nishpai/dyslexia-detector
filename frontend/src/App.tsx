import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { UploadZone } from "@/components/UploadZone";
import { CameraCapture } from "@/components/CameraCapture";
import { ResultView } from "@/components/ResultView";
import type { ClassificationResult } from "@/types";

const API_BASE = "/api";

interface OcrDebugResult {
  has_text: boolean;
  char_count: number;
  word_count: number;
  alpha_ratio: number;
  quality: "good" | "fair" | "poor";
  text: string;
}

export default function App() {
  const [result, setResult] = useState<ClassificationResult | null>(null);
  const [ocrDebug, setOcrDebug] = useState<OcrDebugResult | null>(null);
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrError, setOcrError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"upload" | "camera">("upload");

  function isLikelyImage(file: File) {
    if (file.type.startsWith("image/")) return true;
    return /\.(png|jpe?g|webp)$/i.test(file.name);
  }

  async function fetchUploadOcrPreview(file: File) {
    if (!isLikelyImage(file)) {
      setOcrDebug(null);
      setOcrError(null);
      return;
    }
    setOcrLoading(true);
    setOcrError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_BASE}/debug/ocr-upload`, {
        method: "POST",
        body: form,
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error((data.detail ?? data.error) || "OCR preview failed");
      }
      const data: OcrDebugResult = await res.json();
      setOcrDebug(data);
    } catch (e) {
      setOcrDebug(null);
      setOcrError(e instanceof Error ? e.message : "OCR preview failed");
    } finally {
      setOcrLoading(false);
    }
  }

  async function fetchCameraOcrPreview(imageBase64: string) {
    setOcrLoading(true);
    setOcrError(null);
    try {
      const res = await fetch(`${API_BASE}/debug/ocr-image`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ imageBase64 }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error((data.detail ?? data.error) || "OCR preview failed");
      }
      const data: OcrDebugResult = await res.json();
      setOcrDebug(data);
    } catch (e) {
      setOcrDebug(null);
      setOcrError(e instanceof Error ? e.message : "OCR preview failed");
    } finally {
      setOcrLoading(false);
    }
  }

  async function handleFile(files: FileList | null) {
    if (!files?.length) return;
    const file = files[0];
    console.log("[Upload] File selected:", {
      name: file.name,
      size: file.size,
      type: file.type,
    });
    setError(null);
    setResult(null);
    setOcrDebug(null);
    setOcrError(null);
    await fetchUploadOcrPreview(file);
    setLoading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      console.log("[Upload] Sending POST to", `${API_BASE}/classify/upload`);
      const res = await fetch(`${API_BASE}/classify/upload`, {
        method: "POST",
        body: form,
      });
      console.log("[Upload] Response:", res.status, res.statusText);
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        console.error("[Upload] Error response body:", data);
        throw new Error((data.detail ?? data.error) || "Upload failed");
      }
      const data: ClassificationResult = await res.json();
      console.log("[Upload] Success:", data);
      setResult(data);
    } catch (e) {
      console.error("[Upload] Caught error:", e);
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  async function handleImageBase64(imageBase64: string) {
    console.log("[Camera] Sending image, base64 length:", imageBase64?.length ?? 0);
    setError(null);
    setResult(null);
    setOcrDebug(null);
    setOcrError(null);
    await fetchCameraOcrPreview(imageBase64);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/classify/analyze-image`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ imageBase64 }),
      });
      console.log("[Camera] Response:", res.status, res.statusText);
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        console.error("[Camera] Error response body:", data);
        throw new Error((data.detail ?? data.error) || "Analysis failed");
      }
      const data: ClassificationResult = await res.json();
      console.log("[Camera] Success:", data);
      setResult(data);
    } catch (e) {
      console.error("[Camera] Caught error:", e);
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-violet-50 to-background">
      <header className="border-b bg-card/80 backdrop-blur">
        <div className="container mx-auto flex h-16 items-center px-4">
          <h1 className="text-xl font-bold text-primary">Dyslexia Detection for Kids</h1>
          <p className="ml-3 text-sm text-muted-foreground">Early screening from notes & writing</p>
        </div>
      </header>

      <main className="container mx-auto max-w-3xl px-4 py-8">
        <Card className="mb-8">
          <CardHeader>
            <CardTitle>Add content to analyze</CardTitle>
            <CardDescription>
              Upload notes (PDF, DOCX) or images, or capture with the camera. This is a screening
              aid only—not a diagnosis.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-2">
              <Button
                variant={activeTab === "upload" ? "default" : "outline"}
                onClick={() => setActiveTab("upload")}
              >
                Upload file
              </Button>
              <Button
                variant={activeTab === "camera" ? "default" : "outline"}
                onClick={() => setActiveTab("camera")}
              >
                Camera
              </Button>
            </div>

            {activeTab === "upload" && (
              <UploadZone onFileSelect={handleFile} disabled={loading} />
            )}
            {activeTab === "camera" && (
              <CameraCapture onCapture={handleImageBase64} disabled={loading} />
            )}

            {error && (
              <p className="text-sm text-destructive" role="alert">
                {error}
              </p>
            )}

            {(ocrLoading || ocrDebug || ocrError) && (
              <div className="rounded-lg border bg-muted/20 p-3">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium">OCR Text Preview</p>
                  {ocrDebug && (
                    <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                      ocrDebug.quality === "good"
                        ? "bg-green-100 text-green-700"
                        : ocrDebug.quality === "fair"
                        ? "bg-amber-100 text-amber-700"
                        : "bg-red-100 text-red-700"
                    }`}>
                      {ocrDebug.quality} quality
                    </span>
                  )}
                </div>
                {ocrLoading && <p className="mt-1 text-xs text-muted-foreground">Extracting text…</p>}
                {ocrError && <p className="mt-1 text-xs text-destructive">{ocrError}</p>}
                {ocrDebug && (
                  <>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {ocrDebug.word_count} words • {ocrDebug.char_count} chars • {Math.round(ocrDebug.alpha_ratio * 100)}% alphabetic
                    </p>
                    <pre className="mt-2 max-h-40 overflow-auto rounded bg-background p-2 text-xs whitespace-pre-wrap">
                      {ocrDebug.text || "No readable text detected."}
                    </pre>
                    {ocrDebug.quality === "poor" && (
                      <p className="mt-2 text-xs text-amber-600">
                        Tip: use a well-lit, high-contrast image for better OCR accuracy.
                      </p>
                    )}
                  </>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {result && <ResultView result={result} onReset={() => setResult(null)} />}
      </main>
    </div>
  );
}
