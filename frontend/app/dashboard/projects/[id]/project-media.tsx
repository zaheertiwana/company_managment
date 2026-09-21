"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Download, FileText, Upload } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { isImageType, isVideoType, toDownloadUrl } from "@/lib/utils";
import type { Document } from "@/types";

export function ProjectMedia({ projectId, documents }: { projectId: string; documents: Document[] }) {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isPublic, setIsPublic] = useState(false);

  const handleFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setUploading(true);
    setError(null);
    try {
      for (const file of Array.from(files)) {
        const formData = new FormData();
        formData.append("entity_type", "project");
        formData.append("entity_id", projectId);
        formData.append("is_public", String(isPublic));
        formData.append("file", file);
        const res = await fetch("/api/documents/upload", { method: "POST", body: formData });
        if (!res.ok) {
          const data = await res.json().catch(() => null);
          setError(typeof data?.detail === "string" ? data.detail : `Failed to upload ${file.name}`);
          break;
        }
      }
      router.refresh();
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Photos & Videos</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <Button
              type="button"
              size="sm"
              disabled={uploading}
              onClick={() => inputRef.current?.click()}
            >
              <Upload className="h-4 w-4" />
              {uploading ? "Uploading..." : "Upload Files"}
            </Button>
            <input
              ref={inputRef}
              type="file"
              accept="image/*,video/*"
              multiple
              className="hidden"
              onChange={(e) => handleFiles(e.target.files)}
            />
            <label className="flex items-center gap-1.5 text-sm text-muted-foreground">
              <input
                type="checkbox"
                checked={isPublic}
                onChange={(e) => setIsPublic(e.target.checked)}
              />
              Show on public portfolio
            </label>
          </div>
          {error && <p className="text-sm text-destructive">{error}</p>}
        </div>

        {documents.length === 0 ? (
          <p className="text-sm text-muted-foreground">No photos or videos uploaded yet.</p>
        ) : (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
            {documents.map((doc) => (
              <div key={doc.id} className="flex flex-col gap-2 rounded-md border border-border p-2">
                <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded bg-secondary">
                  {isImageType(doc.file_type) ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={doc.file_url} alt={doc.file_name} className="h-full w-full object-cover" />
                  ) : isVideoType(doc.file_type) ? (
                    <video src={doc.file_url} controls className="h-full w-full object-cover" />
                  ) : (
                    <FileText className="h-8 w-8 text-muted-foreground" />
                  )}
                </div>
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-xs text-muted-foreground" title={doc.file_name}>
                    {doc.file_name}
                  </span>
                  <a
                    href={toDownloadUrl(doc.file_url)}
                    className="shrink-0 rounded-md p-1 text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                    title="Download"
                  >
                    <Download className="h-4 w-4" />
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
