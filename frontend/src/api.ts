import type { Analysis, BatchGrouping, Health, Paper, PageRead, Question, Subject } from './types'

const KEY_STORAGE = 'pyqlens.uploadKey'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(method: string, path: string, body?: unknown, retried = false): Promise<T> {
  const headers: Record<string, string> = {}
  const key = localStorage.getItem(KEY_STORAGE)
  if (key) headers['X-Upload-Key'] = key

  let payload: BodyInit | undefined
  if (body instanceof FormData) {
    payload = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  const res = await fetch(`/api${path}`, { method, headers, body: payload })

  if (res.status === 401 && !retried) {
    const entered = window.prompt('Adding or changing papers needs the upload key. Ask whoever runs this site for it.')
    if (entered) {
      localStorage.setItem(KEY_STORAGE, entered.trim())
      return request<T>(method, path, body, true)
    }
  }
  if (res.status === 401) localStorage.removeItem(KEY_STORAGE)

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
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<Health>('GET', '/health'),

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

  // Photo batches: read each photo, get a suggested split into papers, save each paper.
  readPage: (subjectId: number, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<PageRead>('POST', `/subjects/${subjectId}/read`, form)
  },
  groupPages: (texts: string[]) => request<BatchGrouping>('POST', '/group', { texts }),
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
