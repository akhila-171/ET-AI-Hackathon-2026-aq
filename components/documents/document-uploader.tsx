"use client"

import axios from "axios"
import { useCallback, useRef, useState } from "react"
import { AlertCircle, CheckCircle2, FileText, UploadCloud, X } from "lucide-react"

import { uploadDocument, type UploadResponse } from "@/lib/api"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"

type UploadFile = {
  id: string
  name: string
  size: string
  type: string
  progress: number
  done: boolean
  error?: string
  result?: UploadResponse
}

const typeFromName = (name: string) => {
  const ext = name.split(".").pop()?.toLowerCase()
  if (ext === "pdf") return "PDF"
  if (ext === "doc" || ext === "docx") return "DOCX"
  if (ext === "xls" || ext === "xlsx" || ext === "csv") return "Excel"
  if (["png", "jpg", "jpeg", "gif", "webp"].includes(ext ?? "")) return "Image"
  return "File"
}

const fmtSize = (bytes: number) => {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function DocumentUploader({
  onUploaded,
}: {
  onUploaded?: (doc: UploadResponse) => void
}) {
  const [dragging, setDragging] = useState(false)
  const [files, setFiles] = useState<UploadFile[]>([])
  const inputRef = useRef<HTMLInputElement>(null)

  const uploadSingle = useCallback(
    async (file: File, tempId: string) => {
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        setFiles((prev) =>
          prev.map((f) =>
            f.id === tempId
              ? {
                  ...f,
                  progress: 100,
                  done: false,
                  error: "Only PDF files are currently supported by the backend analyzer.",
                }
              : f,
          ),
        )
        return
      }

      try {
        const result = await uploadDocument(file, (percent) => {
          setFiles((prev) =>
            prev.map((f) =>
              f.id === tempId ? { ...f, progress: Math.min(percent, 95) } : f,
            ),
          )
        })

        setFiles((prev) =>
          prev.map((f) =>
            f.id === tempId
              ? { ...f, progress: 100, done: true, result }
              : f,
          ),
        )
        onUploaded?.(result)
      } catch (err) {
        let message = "Upload failed. Ensure the FastAPI backend is running on port 8000."
        if (axios.isAxiosError(err)) {
          const detail = err.response?.data?.detail
          if (typeof detail === "string" && detail) {
            message = detail
          } else if (err.message) {
            message = err.message
          }
        }
        setFiles((prev) =>
          prev.map((f) =>
            f.id === tempId
              ? { ...f, progress: 100, done: false, error: message }
              : f,
          ),
        )
      }
    },
    [onUploaded],
  )

  const addFiles = useCallback(
    (list: FileList | null) => {
      if (!list) return
      const selected = Array.from(list)
      const incoming: UploadFile[] = selected.map((file) => ({
        id: crypto.randomUUID(),
        name: file.name,
        size: fmtSize(file.size),
        type: typeFromName(file.name),
        progress: 5,
        done: false,
      }))

      setFiles((prev) => [...incoming, ...prev])
      selected.forEach((file, idx) => {
        void uploadSingle(file, incoming[idx].id)
      })
    },
    [uploadSingle],
  )

  return (
    <div className="flex flex-col gap-4">
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          addFiles(e.dataTransfer.files)
        }}
        className={cn(
          "flex cursor-pointer flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed p-10 text-center transition-colors",
          dragging
            ? "border-primary bg-primary/10"
            : "border-border bg-secondary/20 hover:border-primary/50 hover:bg-secondary/40",
        )}
      >
        <div className="flex size-14 items-center justify-center rounded-full bg-primary/15 text-primary">
          <UploadCloud className="size-7" />
        </div>
        <div className="space-y-1">
          <p className="text-sm font-medium">
            Drag &amp; drop files here, or <span className="text-primary">browse</span>
          </p>
          <p className="text-xs text-muted-foreground">
            Upload industrial PDF manuals, inspection reports, and SOPs for AI extraction
          </p>
        </div>
        <div className="flex flex-wrap justify-center gap-2 pt-1">
          {["PDF (Active)", "DOCX (Planned)", "Excel (Planned)", "Image OCR (Planned)"].map((t) => (
            <span key={t} className="rounded-full border border-border bg-background/40 px-2.5 py-0.5 text-xs text-muted-foreground">
              {t}
            </span>
          ))}
        </div>
        <input
          ref={inputRef}
          type="file"
          multiple
          className="hidden"
          onChange={(e) => {
            addFiles(e.target.files)
            e.target.value = ""
          }}
          accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,image/*"
        />
      </div>

      {files.length > 0 && (
        <div className="flex flex-col gap-2">
          {files.map((f) => (
            <div key={f.id} className="flex items-start gap-3 rounded-lg border border-border bg-secondary/30 p-3">
              <div className="flex size-10 shrink-0 items-center justify-center rounded-md bg-primary/15 text-[10px] font-semibold text-primary">
                {f.error ? (
                  <AlertCircle className="size-5 text-destructive" />
                ) : f.done ? (
                  <CheckCircle2 className="size-5 text-chart-3" />
                ) : (
                  <FileText className="size-5" />
                )}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <p className="truncate text-sm font-medium">{f.name}</p>
                  <span className="shrink-0 text-xs text-muted-foreground">{f.size}</span>
                </div>
                <div className="mt-2 flex items-center gap-2">
                  <Progress value={f.progress} className="h-1.5" />
                  <span className="w-10 shrink-0 text-right text-xs tabular-nums text-muted-foreground">
                    {Math.round(f.progress)}%
                  </span>
                </div>

                {f.error && (
                  <p className="mt-2 text-xs text-destructive">{f.error}</p>
                )}

                {f.result && (
                  <div className="mt-3 space-y-2 rounded-lg border border-primary/20 bg-primary/5 p-3">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-xs font-semibold text-primary">AI Summary</p>
                      <span className="text-[11px] text-muted-foreground">
                        {f.result.pages} {f.result.pages === 1 ? "page" : "pages"} indexed
                      </span>
                    </div>
                    <p className="whitespace-pre-wrap text-xs leading-relaxed text-muted-foreground">
                      {f.result.summary}
                    </p>
                    {f.result.equipment_mentioned.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {f.result.equipment_mentioned.map((eq) => (
                          <span
                            key={eq}
                            className="rounded-md bg-background/60 px-2 py-0.5 text-[11px] text-foreground"
                          >
                            {eq}
                          </span>
                        ))}
                      </div>
                    )}
                    {f.result.recommended_actions.length > 0 && (
                      <ul className="space-y-1 pt-1 text-xs text-muted-foreground">
                        {f.result.recommended_actions.map((act) => (
                          <li key={act}>• {act}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </div>
              <Button
                variant="ghost"
                size="icon"
                className="size-8 shrink-0"
                aria-label="Remove"
                onClick={() => setFiles((prev) => prev.filter((x) => x.id !== f.id))}
              >
                <X className="size-4" />
              </Button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
