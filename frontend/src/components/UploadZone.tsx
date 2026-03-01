import { useCallback } from "react";
import { Upload } from "lucide-react";
import { cn } from "@/lib/utils";

const ACCEPT =
  ".pdf,.doc,.docx,.png,.jpg,.jpeg,.webp,application/pdf,image/png,image/jpeg,image/webp";

interface UploadZoneProps {
  onFileSelect: (files: FileList | null) => void;
  disabled?: boolean;
}

export function UploadZone({ onFileSelect, disabled }: UploadZoneProps) {
  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      if (disabled) return;
      onFileSelect(e.dataTransfer.files);
    },
    [onFileSelect, disabled]
  );

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      onFileSelect(e.target.files);
      e.target.value = "";
    },
    [onFileSelect]
  );

  return (
    <label
      className={cn(
        "flex min-h-[140px] cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-muted-foreground/25 bg-muted/30 transition-colors hover:bg-muted/50",
        disabled && "pointer-events-none opacity-60"
      )}
      onDragOver={(e) => e.preventDefault()}
      onDrop={handleDrop}
    >
      <input
        type="file"
        accept={ACCEPT}
        className="sr-only"
        onChange={handleChange}
        disabled={disabled}
      />
      <Upload className="mb-2 h-10 w-10 text-muted-foreground" />
      <span className="text-sm font-medium text-foreground">Drop PDF, DOCX, or image here</span>
      <span className="mt-1 text-xs text-muted-foreground">or click to choose</span>
    </label>
  );
}
