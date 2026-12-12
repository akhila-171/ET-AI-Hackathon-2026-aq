import axios from "axios"

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000",
})

export type UploadedDocument = {
  id: string
  filename: string
  size: string
  size_bytes: number
  type: string
  total_pages: number
  has_text: boolean
  uploaded_at: string
  summary: string
  equipment_mentioned: string[]
  maintenance_risks: string[]
  recommended_actions: string[]
  ai_configured: boolean
}

export type UploadResponse = {
  id: string
  filename: string
  size: string
  size_bytes: number
  pages: number
  has_text: boolean
  summary: string
  equipment_mentioned: string[]
  maintenance_risks: string[]
  recommended_actions: string[]
  ai_configured: boolean
}

export type ChatCitation = {
  source: string
  page: string
  excerpt?: string
}

export type ChatResponse = {
  answer: string
  confidence: number
  citations: ChatCitation[]
  recommendations: string[]
  interaction_id?: string | null
  ai_configured: boolean
}

export async function uploadDocument(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<UploadResponse> {
  const formData = new FormData()
  formData.append("file", file)

  const response = await api.post<UploadResponse>("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (progressEvent) => {
      if (!onProgress) return
      const percent = Math.round(
        (progressEvent.loaded * 100) / (progressEvent.total || 1),
      )
      onProgress(percent)
    },
  })

  return response.data
}

export async function fetchDocuments(): Promise<UploadedDocument[]> {
  const response = await api.get<{ documents: UploadedDocument[] }>("/documents")
  return response.data.documents ?? []
}

export async function deleteDocument(docId: string): Promise<void> {
  await api.delete(`/documents/${encodeURIComponent(docId)}`)
}

export async function askAssistant(
  question: string,
  documentId?: string | null,
  previousInteractionId?: string | null,
): Promise<ChatResponse> {
  const response = await api.post<ChatResponse>("/chat", {
    question,
    document_id: documentId || undefined,
    previous_interaction_id: previousInteractionId || undefined,
  })
  return response.data
}