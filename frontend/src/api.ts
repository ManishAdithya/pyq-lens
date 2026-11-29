import { serverAnswered, serverWaking } from './serverStatus'
import type { Analysis, BatchGrouping, Health, Paper, PageRead, Question, Subject } from './types'

let getToken: (() => Promise<string | undefined>) | undefined

export function setTokenProvider(provider: typeof getToken) {
  getToken = provider
}

// Optional OCR helper (e.g. on Modal, with far more CPU than the
// main server). Photos are read there when it answers; otherwise here.
let ocrHelper = ''

export function setOcrHelper(url: string | undefined) {
  ocrHelper = (url ?? '').replace(/\/+$/, '')
}

// The shared website takes PDFs only (photos are too slow there); a copy on
// someone's own computer takes photos too. Set from /api/health at start-up.
let photos = true

export function setPhotosAllowed(allowed: boolean | undefined) {
  photos = allowed !== false
}

export function photosAllowed(): boolean {
  return photos
}

/** File types the upload pickers offer. */
export function uploadAccept(): string {
  return photos ? '.pdf,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff,.txt' : '.pdf,.txt'
}

/** Wake a sleeping helper early (no sign-in needed for /health). */
export function warmOcrHelper() {
  if (ocrHelper) void fetch(`${ocrHelper}/api/health`, { cache: 'no-store' }).catch(() => undefined)
}

// Data requests (GETs) normally answer in about a second. One that takes this
// long is almost always Render waking the server up, so show the toast.
const WAKING_AFTER_MS = 5000
// While waking, Render answers with its own HTML loading page; keep retrying
// for up to this long (waking takes about a minute).
const WAKING_GIVE_UP_MS = 150_000
const RETRY_EVERY_MS = 4000

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  responseType: 'json' | 'blob' = 'json',
  base = '',
  signal?: AbortSignal,
): Promise<T> {
  const headers: Record<string, string> = {}
  if (getToken && path !== '/health') {
    const token = await getToken()
    if (!token) throw new ApiError(401, 'Sign in to open your workspace.')
    headers.Authorization = `Bearer ${token}`
  }

  let payload: BodyInit | undefined
  if (body instanceof FormData) {
    payload = body
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  const mainServer = base === ''
  const started = Date.now()
  let res: Response
  for (;;) {
    // Photo reading is slow on purpose (OCR), so only GETs count as "slow".
    const slow = mainServer && method === 'GET' ? setTimeout(serverWaking, WAKING_AFTER_MS) : undefined
    try {
      res = await fetch(`${base}/api${path}`, { method, headers, body: payload, cache: 'no-store', signal })
    } finally {
      clearTimeout(slow)
    }
    if (!mainServer) break
    // This server never answers /api with HTML, so an HTML reply is Render's
    // loading page: the request never reached PYQ Lens and is safe to resend.
    const renderPage = (res.headers.get('content-type') ?? '').includes('text/html')
    // 502-504 while a new version deploys; only GETs are retried for these.
    const restarting = method === 'GET' && [502, 503, 504].includes(res.status)
    if ((renderPage || restarting) && Date.now() - started < WAKING_GIVE_UP_MS) {
      serverWaking()
      await pause(RETRY_EVERY_MS)
      continue
    }
    serverAnswered()
    break
  }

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

  // Photo batches: read each photo, get a suggested split into papers, save each paper.
  readPage: async (subjectId: number, file: File): Promise<PageRead> => {
    const form = new FormData()
    form.append('file', file)
    if (ocrHelper) {
      // A sleeping helper takes ~1 min to wake; after 3 minutes give up on it.
      const timeout = new AbortController()
      const timer = setTimeout(() => timeout.abort(), 180_000)
      try {
        return { ...(await request<PageRead>('POST', '/ocr', form, 'json', ocrHelper, timeout.signal)), helper: true }
      } catch (e) {
        // A file the helper read and rejected (bad image, too large) would fail
        // here too; anything else (asleep, down, network) falls back.
        if (e instanceof ApiError && (e.status === 413 || e.status === 422)) throw e
      } finally {
        clearTimeout(timer)
      }
    }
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
