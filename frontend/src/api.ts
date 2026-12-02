import type { Analysis, BatchGrouping, Health, Paper, PageRead, Question, Subject } from './types'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(method: string, path: string, body?: unknown, responseType: 'json' | 'blob' = 'json'): Promise<T> {
  const headers: Record<string, string> = {}
  let payload: BodyInit | undefined
  if (body instanceof FormData) {
    payload = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  const res = await fetch(`/api${path}`, { method, headers, body: payload, cache: 'no-store' })

  if (!res.ok) {
    let message = `${res.status} ${res.statusText}`
    try {
      const data = await res.json()
      if (typeof data.detail === 'string') message = data.detail
      else if (Array.isArray(data.detail)) message = data.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, message)
  }
  if (res.status === 204) return undefined as T
  if (responseType === 'blob') return res.blob() as Promise<T>
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<Health>('GET', '/health'),
  figure: (id: number) => request<Blob>('GET', `/figures/${id}`, undefined, 'blob'),

  subjects: () => request<Subject[]>('GET', '/subjects'),
  subject: (id: number) => request<Subject>('GET', `/subjects/${id}`),
  createSubject: (body: { name: string; code?: string; syllabus?: string }) =>
    request<Subject>('POST', '/subjects', body),
  updateSubject: (id: number, body: Partial<Pick<Subject, 'name' | 'code' | 'syllabus'>>) =>
    request<Subject>('PATCH', `/subjects/${id}`, body),
  deleteSubject: (id: number) => request<void>('DELETE', `/subjects/${id}`),

  papers: (subjectId: number) => request<Paper[]>('GET', `/subjects/${subjectId}/papers`),
  uploadPaper: (subjectId: number, form: FormData) =>
    request<Paper>('POST', `/subjects/${subjectId}/papers`, form),
  updatePaper: (id: number, body: { year?: number; label?: string }) =>
    request<Paper>('PATCH', `/papers/${id}`, body),
  deletePaper: (id: number) => request<void>('DELETE', `/papers/${id}`),

  questions: (paperId: number) => request<Question[]>('GET', `/papers/${paperId}/questions`),
  addQuestion: (paperId: number, body: { number: string; text: string; marks: number | null }) =>
    request<Question>('POST', `/papers/${paperId}/questions`, body),
  updateQuestion: (id: number, body: Partial<Pick<Question, 'number' | 'text' | 'marks'>>) =>
    request<Question>('PATCH', `/questions/${id}`, body),
  deleteQuestion: (id: number) => request<void>('DELETE', `/questions/${id}`),

  analysis: (subjectId: number) => request<Analysis>('GET', `/subjects/${subjectId}/analysis`),

  // Batches of photos and PDF pages: read each one, get a suggested split into papers, save each paper.
  readPage: (subjectId: number, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<PageRead>('POST', `/subjects/${subjectId}/read`, form)
  },
  // A PDF that may hold several papers: keep it on the server, get a preview of each page, read one page at a time.
  openPdf: (subjectId: number, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<{ token: string; pages: string[] }>('POST', `/subjects/${subjectId}/pdf`, form)
  },
  readPdfPage: (subjectId: number, token: string, page: number) =>
    request<PageRead>('POST', `/subjects/${subjectId}/pdf/${token}/${page}`),
  groupPages: (texts: string[], sources: (string | null)[] = []) =>
    request<BatchGrouping>('POST', '/group', { texts, sources }),
  paperFromPages: (
    subjectId: number,
    body: {
      year: number
      label: string
      texts: string[]
      filenames: string[]
      ocr_used: boolean
      figures: Record<string, string>
    },
  ) => request<Paper>('POST', `/subjects/${subjectId}/papers/from-pages`, body),
}
