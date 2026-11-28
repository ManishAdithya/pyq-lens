// Photo batches live here, outside any component, so switching sections (or
// subjects) doesn't throw away photos that are being read or reviewed.
// Reading carries on in the background; the Papers screen just shows the state.
// Everything is in memory: a page reload still loses an unsaved batch, so the
// app warns before the tab is closed or reloaded (see App.tsx).

import { useSyncExternalStore } from 'react'
import { api, warmOcrHelper } from './api'
import type { PageInfo, PageRead } from './types'

export interface Photo {
  file: File
  url: string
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
  phase: 'reading' | 'review' | 'saving' | 'done'
  error: string
  nextKey: number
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

export function closeAllBatches() {
  for (const subjectId of batches.keys()) closeBatch(subjectId)
}

export function startBatch(subjectId: number, files: File[]) {
  warmOcrHelper() // a sleeping helper starts waking while the first upload begins
  closeBatch(subjectId)
  const id = Date.now()
  batches.set(subjectId, {
    id,
    subjectId,
    photos: files.map((file) => ({ file, url: URL.createObjectURL(file), status: 'waiting' })),
    drafts: null,
    skipped: [],
    phase: 'reading',
    error: '',
    nextKey: 1,
  })
  emit()
  void read(subjectId, id, files)
}

async function read(subjectId: number, id: number, files: File[]) {
  const setPhoto = (i: number, patch: Partial<Photo>) =>
    update(subjectId, id, (b) => ({ ...b, photos: b.photos.map((p, j) => (j === i ? { ...p, ...patch } : p)) }))

  const reads: (PageRead | null)[] = []
  for (let i = 0; i < files.length; i++) {
    if (batches.get(subjectId)?.id !== id) return // cancelled
    setPhoto(i, { status: 'reading' })
    try {
      const r = await api.readPage(subjectId, files[i])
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
      error: 'None of the photos could be read. Try sharper, well-lit photos, one page per photo.',
    }))
    return
  }
  try {
    const g = await api.groupPages(ok.map((i) => reads[i]!.text))
    const toPhoto = (k: number) => ok[k]
    update(subjectId, id, (b) => {
      let key = b.nextKey
      return {
        ...b,
        photos: b.photos.map((p, i) => ({ ...p, info: ok.includes(i) ? g.pages[ok.indexOf(i)] : undefined })),
        drafts: g.groups.map((grp) => ({
          key: key++,
          label: grp.label,
          year: grp.year ? String(grp.year) : '',
          pages: grp.pages.map(toPhoto),
        })),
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
        filenames: d.pages.map((i) => photos[i].file.name),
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
