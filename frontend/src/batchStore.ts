// Batches of photos and PDF pages live here, outside any component, so
// switching sections (or subjects) doesn't throw away pages that are being
// read or reviewed. Reading carries on in the background; the Papers screen
// just shows the state.
// Everything is in memory: a page reload still loses an unsaved batch, so the
// app warns before the tab is closed or reloaded (see App.tsx).
//
// A PDF may hold one exam or several. Each of its pages becomes an entry
// here, like a photo, and the server cuts the PDF where a new exam starts.

import { useSyncExternalStore } from 'react'
import { api } from './api'
import type { PageInfo, PageRead } from './types'

export interface Photo {
  name: string // file name; for a PDF page, the PDF's name
  url: string // the photo, or a preview of the PDF page
  file?: File // photos only
  pdf?: { token: string; page: number; pages: number } // PDF pages only (page is 0-based)
  status: 'waiting' | 'reading' | 'read' | 'error'
  read?: PageRead
  info?: PageInfo
  error?: string
}

export interface Draft {
  key: number
  label: string
  year: string
  pages: number[] // photo indexes, in reading order
  status?: 'saving' | 'saved' | 'error'
  message?: string
}

export interface Batch {
  id: number
  subjectId: number
  photos: Photo[]
  drafts: Draft[] | null
  skipped: number[]
  phase: 'opening' | 'reading' | 'review' | 'saving' | 'done'
  opening: string // the PDF being opened
  error: string
  nextKey: number
}

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
const IMAGE_RE = /\.(png|jpe?g|webp|tiff?|bmp|heic)$/i

export const isImage = (f: File) => IMAGE_RE.test(f.name) || f.type.startsWith('image/')
export const isPdf = (f: File) => /\.pdf$/i.test(f.name) || f.type === 'application/pdf'

// "OS_May_2023_endsem.pdf" -> year 2023, label "May 2023".
// Dates that cameras and WhatsApp put in file names ("WhatsApp Image 2026-11-27",
// "IMG_20261127_101500") are when the photo was taken, not the exam year, so
// they are removed before guessing.
export function guessFromName(name: string): { year: string; label: string } {
  const cleaned = name
    .replace(/(19|20)\d{2}[-_.](0?[1-9]|1[0-2])[-_.]\d{1,2}/g, ' ')
    .replace(/(19|20)\d{2}(0[1-9]|1[0-2])\d{2}([_-]?\d{4,6})?/g, ' ')
    .replace(/whatsapp|img|image|photo|scan|screenshot/gi, ' ')
  const year = cleaned.match(/(19|20)\d{2}/)?.[0] ?? ''
  const lower = cleaned.toLowerCase()
  const month = MONTHS.find((m) => new RegExp(`(^|[^a-z])${m}`).test(lower))
  const label = month && year ? `${month[0].toUpperCase()}${month.slice(1)} ${year}` : year
  return { year, label }
}

const batches = new Map<number, Batch>()
const listeners = new Set<() => void>()
let snapshot: Batch[] = []

function emit() {
  snapshot = [...batches.values()]
  listeners.forEach((l) => l())
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function update(subjectId: number, batchId: number, fn: (b: Batch) => Batch) {
  const b = batches.get(subjectId)
  if (!b || b.id !== batchId) return // closed or replaced meanwhile
  batches.set(subjectId, fn(b))
  emit()
}

export function useBatch(subjectId: number): Batch | undefined {
  return useSyncExternalStore(subscribe, () => batches.get(subjectId))
}

export function useAllBatches(): Batch[] {
  return useSyncExternalStore(subscribe, () => snapshot)
}

export function hasUnsaved(b: Batch | undefined): boolean {
  return !!b && b.phase !== 'done'
}

export function closeBatch(subjectId: number) {
  const b = batches.get(subjectId)
  if (!b) return
  b.photos.forEach((p) => URL.revokeObjectURL(p.url))
  batches.delete(subjectId)
  emit()
}

/** Start reading photos and PDFs (in the order given) as one batch. */
export function startBatch(subjectId: number, files: File[]) {
  closeBatch(subjectId)
  const id = Date.now()
  const hasPdf = files.some(isPdf)
  batches.set(subjectId, {
    id,
    subjectId,
    photos: hasPdf ? [] : files.map((file) => ({ file, name: file.name, url: URL.createObjectURL(file), status: 'waiting' })),
    drafts: null,
    skipped: [],
    phase: hasPdf ? 'opening' : 'reading',
    opening: '',
    error: '',
    nextKey: 1,
  })
  emit()
  void run(subjectId, id, files, hasPdf)
}

async function dataUrlToObjectUrl(src: string): Promise<string> {
  // A data: URL can't be opened in a new tab, so previews become blob: URLs.
  const blob = await (await fetch(src)).blob()
  return URL.createObjectURL(blob)
}

async function run(subjectId: number, id: number, files: File[], hasPdf: boolean) {
  const alive = () => batches.get(subjectId)?.id === id
  if (hasPdf) {
    // Each PDF becomes one entry per page, in place, keeping the files' order.
    const photos: Photo[] = []
    const problems: string[] = []
    for (const file of files) {
      if (!alive()) return
      if (!isPdf(file)) {
        photos.push({ file, name: file.name, url: URL.createObjectURL(file), status: 'waiting' })
        continue
      }
      update(subjectId, id, (b) => ({ ...b, opening: file.name }))
      try {
        const opened = await api.openPdf(subjectId, file)
        const urls = await Promise.all(opened.pages.map(dataUrlToObjectUrl))
        urls.forEach((url, page) =>
          photos.push({ name: file.name, url, pdf: { token: opened.token, page, pages: urls.length }, status: 'waiting' }),
        )
      } catch (e) {
        problems.push((e as Error).message)
      }
    }
    if (!alive()) {
      photos.forEach((p) => URL.revokeObjectURL(p.url))
      return
    }
    update(subjectId, id, (b) => ({ ...b, photos, phase: 'reading', opening: '', error: problems.join(' ') }))
    if (!photos.length) {
      update(subjectId, id, (b) => ({ ...b, drafts: [], phase: 'review' }))
      return
    }
  }
  await read(subjectId, id)
}

async function read(subjectId: number, id: number) {
  const setPhoto = (i: number, patch: Partial<Photo>) =>
    update(subjectId, id, (b) => ({ ...b, photos: b.photos.map((p, j) => (j === i ? { ...p, ...patch } : p)) }))

  const photos = batches.get(subjectId)!.photos
  const reads: (PageRead | null)[] = []
  for (let i = 0; i < photos.length; i++) {
    if (batches.get(subjectId)?.id !== id) return // cancelled
    setPhoto(i, { status: 'reading' })
    const p = photos[i]
    try {
      const r = p.pdf ? await api.readPdfPage(subjectId, p.pdf.token, p.pdf.page) : await api.readPage(subjectId, p.file!)
      reads.push(r)
      setPhoto(i, { status: 'read', read: r })
    } catch (e) {
      reads.push(null)
      setPhoto(i, { status: 'error', error: (e as Error).message })
    }
  }

  const ok = reads.map((r, i) => (r && r.text.trim() ? i : -1)).filter((i) => i >= 0)
  if (!ok.length) {
    update(subjectId, id, (b) => ({
      ...b,
      drafts: [],
      phase: 'review',
      error: 'None of the pages could be read. For photos, try sharper, well-lit shots, one page per photo.',
    }))
    return
  }
  try {
    const g = await api.groupPages(
      ok.map((i) => reads[i]!.text),
      ok.map((i) => photos[i].pdf?.token ?? null),
    )
    const toPhoto = (k: number) => ok[k]
    update(subjectId, id, (b) => {
      let key = b.nextKey
      return {
        ...b,
        photos: b.photos.map((p, i) => ({ ...p, info: ok.includes(i) ? g.pages[ok.indexOf(i)] : undefined })),
        drafts: g.groups.map((grp) => {
          const pages = grp.pages.map(toPhoto)
          // No exam header to go by: a PDF's file name often has the year ("OS_May_2023.pdf").
          const names = new Set(pages.map((i) => b.photos[i].name))
          const fromName = names.size === 1 && b.photos[pages[0]].pdf ? guessFromName([...names][0]) : { year: '', label: '' }
          return {
            key: key++,
            label: grp.label || fromName.label,
            year: grp.year ? String(grp.year) : fromName.year,
            pages,
          }
        }),
        skipped: [
          ...g.pages.filter((p) => p.duplicate_of !== null).map((p) => toPhoto(p.index)),
          ...reads.map((_, i) => (ok.includes(i) ? -1 : i)).filter((i) => i >= 0),
        ],
        phase: 'review',
        nextKey: key,
      }
    })
  } catch (e) {
    update(subjectId, id, (b) => ({
      ...b,
      error: (e as Error).message,
      drafts: [{ key: b.nextKey, label: '', year: '', pages: ok }],
      nextKey: b.nextKey + 1,
      phase: 'review',
    }))
  }
}

// ------------------------------------------------------------ review edits

export const SKIP = -1
export const NEW = -2

export function movePhoto(subjectId: number, photo: number, target: number) {
  const b = batches.get(subjectId)
  if (!b?.drafts) return
  update(subjectId, b.id, (b) => {
    const drafts = b.drafts!.map((d) => ({ ...d, pages: d.pages.filter((p) => p !== photo) }))
    const skipped = b.skipped.filter((p) => p !== photo)
    if (target === SKIP) return { ...b, drafts, skipped: [...skipped, photo] }
    if (target === NEW) {
      return { ...b, drafts: [...drafts, { key: b.nextKey, label: '', year: '', pages: [photo] }], skipped, nextKey: b.nextKey + 1 }
    }
    return { ...b, drafts: drafts.map((d) => (d.key === target ? { ...d, pages: [...d.pages, photo] } : d)), skipped }
  })
}

export function shiftPhoto(subjectId: number, draftKey: number, pos: number, dir: -1 | 1) {
  const b = batches.get(subjectId)
  if (!b?.drafts) return
  update(subjectId, b.id, (b) => ({
    ...b,
    drafts: b.drafts!.map((d) => {
      if (d.key !== draftKey) return d
      const j = pos + dir
      if (j < 0 || j >= d.pages.length) return d
      const pages = [...d.pages]
      ;[pages[pos], pages[j]] = [pages[j], pages[pos]]
      return { ...d, pages }
    }),
  }))
}

export function editDraft(subjectId: number, key: number, patch: Partial<Draft>) {
  const b = batches.get(subjectId)
  if (!b?.drafts) return
  update(subjectId, b.id, (b) => ({ ...b, drafts: b.drafts!.map((d) => (d.key === key ? { ...d, ...patch } : d)) }))
}

export async function saveBatch(subjectId: number, onSaved: () => Promise<void>) {
  const b = batches.get(subjectId)
  if (!b?.drafts) return
  const id = b.id
  const toSave = b.drafts.filter((d) => d.pages.length > 0 && d.status !== 'saved')
  update(subjectId, id, (b) => ({ ...b, error: '', phase: 'saving' }))
  for (const d of toSave) {
    editDraft(subjectId, d.key, { status: 'saving', message: undefined })
    const photos = batches.get(subjectId)!.photos
    try {
      const paper = await api.paperFromPages(subjectId, {
        year: Number(d.year),
        label: d.label.trim() || d.year,
        texts: d.pages.map((i) => photos[i].read!.text),
        // A PDF's pages all share its name; list it once.
        filenames: [...new Set(d.pages.map((i) => photos[i].name))],
        ocr_used: d.pages.some((i) => photos[i].read?.ocr_used),
        // Diagrams cut out of these photos; the server attaches each to its question.
        figures: Object.fromEntries(d.pages.flatMap((i) => (photos[i].read?.figures ?? []).map((f) => [f.id, f.src]))),
      })
      const extra = paper.warnings?.length ? ` · ${paper.warnings.join(' ')}` : ''
      editDraft(subjectId, d.key, { status: 'saved', message: `${paper.question_count} questions saved${extra}` })
    } catch (e) {
      editDraft(subjectId, d.key, { status: 'error', message: (e as Error).message })
    }
  }
  const failed = batches.get(subjectId)?.drafts?.some((d) => d.status === 'error')
  update(subjectId, id, (b) => ({ ...b, phase: failed ? 'review' : 'done' }))
  await onSaved()
}
