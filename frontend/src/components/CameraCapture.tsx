import { useCallback, useRef, useState } from "react";
import { Camera, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

interface CameraCaptureProps {
  onCapture: (imageBase64: string) => void;
  disabled?: boolean;
}

export function CameraCapture({ onCapture, disabled }: CameraCaptureProps) {
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [error, setError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);

  const startCamera = useCallback(async () => {
    setError(null);
    try {
      const media = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      setStream(media);
      if (videoRef.current) {
        videoRef.current.srcObject = media;
      }
    } catch (e) {
      setError("Camera access denied or not available.");
    }
  }, []);

  const stopCamera = useCallback(() => {
    stream?.getTracks().forEach((t) => t.stop());
    setStream(null);
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, [stream]);

  const capture = useCallback(() => {
    const video = videoRef.current;
    if (!video || !stream || disabled) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0);
    const data = canvas.toDataURL("image/png");
    stopCamera();
    onCapture(data);
  }, [stream, disabled, onCapture, stopCamera]);

  return (
    <div className="space-y-3">
      {!stream ? (
        <Button type="button" variant="outline" onClick={startCamera} disabled={disabled}>
          <Camera className="mr-2 h-4 w-4" />
          Open camera
        </Button>
      ) : (
        <div className="space-y-2">
          <div className="relative overflow-hidden rounded-lg border bg-muted">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="h-auto w-full max-h-[280px] object-cover"
            />
          </div>
          <div className="flex gap-2">
            <Button type="button" onClick={capture} disabled={disabled}>
              <Camera className="mr-2 h-4 w-4" />
              Capture
            </Button>
            <Button type="button" variant="outline" onClick={stopCamera}>
              <RefreshCw className="mr-2 h-4 w-4" />
              Cancel
            </Button>
          </div>
        </div>
      )}
      {error && <p className="text-sm text-destructive">{error}</p>}
    </div>
  );
}
