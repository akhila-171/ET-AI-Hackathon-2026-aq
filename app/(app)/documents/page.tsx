"use client"

import { useCallback, useEffect, useState } from "react"
import Link from "next/link"
import { FileText, Sparkles, Trash2 } from "lucide-react"

import { PageHeading } from "@/components/page-heading"
import { DocumentUploader } from "@/components/documents/document-uploader"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { deleteDocument, fetchDocuments, type UploadedDocument } from "@/lib/api"

function formatRelativeTime(iso: string) {
  if (!iso) return "Just now"
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return date.toLocaleString()
}

export default function DocumentsPage() {
  const [docs, setDocs] = useState<UploadedDocument[]>([])
  const [selectedDoc, setSelectedDoc] = useState<UploadedDocument | null>(null)
  const [loading, setLoading] = useState(true)
  const [backendOffline, setBackendOffline] = useState(false)

  const loadDocs = useCallback(async () => {
    try {
      const items = await fetchDocuments()
      setDocs(items)
      setBackendOffline(false)
      setSelectedDoc((prev) => (prev ? items.find((d) => d.id === prev.id) ?? null : items[0] ?? null))
    } catch {
      setBackendOffline(true)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadDocs()
  }, [loadDocs])

  const totalPages = docs.reduce((sum, d) => sum + (d.total_pages || 0), 0)
  const totalBytes = docs.reduce((sum, d) => sum + (d.size_bytes || 0), 0)
  const storageText =
    totalBytes < 1024 * 1024
      ? `${Math.round(totalBytes / 1024)} KB`
      : `${(totalBytes / (1024 * 1024)).toFixed(1)} MB`

  const stats = [
    { label: "Indexed documents", value: String(docs.length) },
    { label: "Indexed pages", value: String(totalPages) },
    { label: "Storage used", value: storageText },
    { label: "AI engine", value: backendOffline ? "Offline" : "Connected" },
  ]

  const handleDelete = async (id: string) => {
    try {
      await deleteDocument(id)
      await loadDocs()
    } catch {
      // keep state unchanged if delete fails
    }
  }

  return (
    <>
      <PageHeading
        title="Document Upload"
        description="Upload manuals, inspection reports and logs. Files are auto-indexed and made searchable by the AI."
        action={
          <Button render={<Link href="/assistant" />} nativeButton={false}>
            <Sparkles data-icon="inline-start" />
            Ask AI Assistant
          </Button>
        }
      />

      <div className="mb-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map((s) => (
          <Card key={s.label} className="glass">
            <CardHeader className="pb-2">
              <CardDescription className="text-xs">{s.label}</CardDescription>
              <CardTitle className="text-xl tabular-nums">{s.value}</CardTitle>
            </CardHeader>
          </Card>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="glass lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Upload files</CardTitle>
            <CardDescription>Drag PDFs onto the area below to extract pages and generate AI summaries</CardDescription>
          </CardHeader>
          <CardContent>
            <DocumentUploader onUploaded={() => void loadDocs()} />
          </CardContent>
        </Card>

        <Card className="glass">
          <CardHeader>
            <CardTitle className="text-base">Processing pipeline</CardTitle>
            <CardDescription>How documents become intelligence</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            {[
              { step: "01", title: "Ingest", detail: "Page-by-page PDF text extraction via PyPDF" },
              { step: "02", title: "Analyze", detail: "Gemini extracts summary, equipment & risks" },
              { step: "03", title: "Index", detail: "Page-referenced chunks indexed for Q&A" },
              { step: "04", title: "Cite", detail: "AI Assistant answers with exact page citations" },
            ].map((s) => (
              <div key={s.step} className="flex gap-3">
                <span className="font-mono text-xs text-primary">{s.step}</span>
                <div className="space-y-0.5">
                  <p className="text-sm font-medium">{s.title}</p>
                  <p className="text-xs text-muted-foreground">{s.detail}</p>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <Card className="glass mt-4">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <FileText className="size-4 text-primary" />
            Indexed documents
          </CardTitle>
          <CardDescription>
            {backendOffline
              ? "FastAPI backend unreachable on port 8000. Start uvicorn to view and upload documents."
              : "Click a document row to inspect its AI summary, equipment, and risks"}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="py-6 text-center text-sm text-muted-foreground">Loading indexed documents…</p>
          ) : docs.length === 0 ? (
            <p className="py-6 text-center text-sm text-muted-foreground">
              No documents indexed yet. Upload a PDF above to get started.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Pages</TableHead>
                    <TableHead>Size</TableHead>
                    <TableHead className="text-right">Uploaded</TableHead>
                    <TableHead className="w-10" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {docs.map((f) => (
                    <TableRow
                      key={f.id}
                      onClick={() => setSelectedDoc(f)}
                      className="cursor-pointer"
                    >
                      <TableCell className="font-medium">{f.filename}</TableCell>
                      <TableCell>
                        <span className="rounded-md bg-primary/15 px-2 py-0.5 text-xs font-medium text-primary">
                          {f.type}
                        </span>
                      </TableCell>
                      <TableCell className="text-muted-foreground tabular-nums">{f.total_pages}</TableCell>
                      <TableCell className="text-muted-foreground">{f.size}</TableCell>
                      <TableCell className="text-right text-muted-foreground">
                        {formatRelativeTime(f.uploaded_at)}
                      </TableCell>
                      <TableCell>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="size-7"
                          aria-label={`Delete ${f.filename}`}
                          onClick={(e) => {
                            e.stopPropagation()
                            void handleDelete(f.id)
                          }}
                        >
                          <Trash2 className="size-3.5 text-muted-foreground hover:text-destructive" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}

          {selectedDoc && (
            <div className="mt-4 space-y-3 rounded-xl border border-border bg-secondary/20 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold">{selectedDoc.filename}</p>
                <span className="text-xs text-muted-foreground">
                  {selectedDoc.total_pages} pages · {selectedDoc.size}
                </span>
              </div>
              <p className="whitespace-pre-wrap text-xs leading-relaxed text-muted-foreground">
                {selectedDoc.summary}
              </p>
              {selectedDoc.maintenance_risks.length > 0 && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-foreground">Identified Risks</p>
                  <ul className="space-y-1 text-xs text-muted-foreground">
                    {selectedDoc.maintenance_risks.map((r) => (
                      <li key={r}>• {r}</li>
                    ))}
                  </ul>
                </div>
              )}
              {selectedDoc.recommended_actions.length > 0 && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-primary">Recommended Actions</p>
                  <ul className="space-y-1 text-xs text-muted-foreground">
                    {selectedDoc.recommended_actions.map((a) => (
                      <li key={a}>• {a}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </>
  )
}
