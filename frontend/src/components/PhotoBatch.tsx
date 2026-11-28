import { useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api'
import type { PageInfo, PageRead } from '../types'

interface Photo {
  file: File
  url: string
  status: 'waiting' | 'reading' | 'read' | 'error'
  read?: PageRead
  info?: PageInfo
  error?: string
}

interface Draft {
  key: number
  label: string
  year: string
  pages: number[] // photo indexes, in reading order
  status?: 'saving' | 'saved' | 'error'
  message?: string
}

const SKIP = -1
const NEW = -2

/**
 * A pile of phone photos -> one or more papers.
 * 1. read every photo (OCR) with visible progress,
 * 2. ask the server which photos belong together (exam header = new paper,
 *    numbering continues a paper, repeat shots skipped),
 * 3. let the user check and fix that with thumbnails, then save each paper.
 */
export default function PhotoBatch({
  subjectId,
  files,
  onSaved,
  onClose,
}: {
  subjectId: number
  files: File[]
  onSaved: () => Promise<void>
  onClose: () => void
}) {
  const [photos, setPhotos] = useState<Photo[]>(() =>
    files.map((file) => ({ file, url: URL.createObjectURL(file), status: 'waiting' })),
  )
  const [drafts, setDrafts] = useState<Draft[] | null>(null)
  const [skipped, setSkipped] = useState<number[]>([])
  const [phase, setPhase] = useState<'reading' | 'review' | 'saving' | 'done'>('reading')
  const [error, setError] = useState('')
  const nextKey = useRef(1)
  const started = useRef(false)

  // Free the thumbnail blobs when the batch goes away.
  useEffect(() => () => photos.forEach((p) => URL.revokeObjectURL(p.url)), []) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (started.current) return
    started.current = true
    ;(async () => {
      const reads: (PageRead | null)[] = []
      for (let i = 0; i < files.length; i++) {
        setPhotos((ps) => ps.map((p, j) => (j === i ? { ...p, status: 'reading' } : p)))
        try {
          const read = await api.readPage(subjectId, files[i])
          reads.push(read)
          setPhotos((ps) => ps.map((p, j) => (j === i ? { ...p, status: 'read', read } : p)))
        } catch (e) {
          reads.push(null)
          setPhotos((ps) => ps.map((p, j) => (j === i ? { ...p, status: 'error', error: (e as Error).message } : p)))
        }
      }
      const ok = reads.map((r, i) => (r && r.text.trim() ? i : -1)).filter((i) => i >= 0)
      if (!ok.length) {
        setError('None of the photos could be read. Try sharper, well-lit photos, one page per photo.')
        setDrafts([])
        setPhase('review')
        return
      }
      try {
        const g = await api.groupPages(ok.map((i) => reads[i]!.text))
        const toPhoto = (k: number) => ok[k]
        setPhotos((ps) => ps.map((p, i) => ({ ...p, info: ok.includes(i) ? g.pages[ok.indexOf(i)] : undefined })))
        setDrafts(
          g.groups.map((grp) => ({
            key: nextKey.current++,
            label: grp.label,
            year: grp.year ? String(grp.year) : '',
            pages: grp.pages.map(toPhoto),
          })),
        )
        setSkipped([
          ...g.pages.filter((p) => p.duplicate_of !== null).map((p) => toPhoto(p.index)),
          ...reads.map((_, i) => (ok.includes(i) ? -1 : i)).filter((i) => i >= 0),
        ])
      } catch (e) {
        setError((e as Error).message)
        setDrafts([{ key: nextKey.current++, label: '', year: '', pages: ok }])
      }
      setPhase('review')
    })()
  }, [files, subjectId])

  const readCount = photos.filter((p) => p.status === 'read' || p.status === 'error').length

  function moveTo(photo: number, target: number) {
    if (!drafts) return
    const without = drafts.map((d) => ({ ...d, pages: d.pages.filter((p) => p !== photo) }))
    const skippedNow = skipped.filter((p) => p !== photo)
    if (target === SKIP) {
      setDrafts(without)
      setSkipped([...skippedNow, photo])
    } else if (target === NEW) {
      setDrafts([...without, { key: nextKey.current++, label: '', year: '', pages: [photo] }])
      setSkipped(skippedNow)
    } else {
      setDrafts(without.map((d) => (d.key === target ? { ...d, pages: [...d.pages, photo] } : d)))
      setSkipped(skippedNow)
    }
  }

  function shift(draftKey: number, pos: number, dir: -1 | 1) {
    setDrafts((ds) =>
      ds!.map((d) => {
        if (d.key !== draftKey) return d
        const j = pos + dir
        if (j < 0 || j >= d.pages.length) return d
        const pages = [...d.pages]
        ;[pages[pos], pages[j]] = [pages[j], pages[pos]]
        return { ...d, pages }
      }),
    )
  }

  function edit(key: number, patch: Partial<Draft>) {
    setDrafts((ds) => ds!.map((d) => (d.key === key ? { ...d, ...patch } : d)))
  }

  const toSave = (drafts ?? []).filter((d) => d.pages.length > 0 && d.status !== 'saved')
  const missingYear = toSave.some((d) => !/^\d{4}$/.test(d.year))

  async function saveAll() {
    setError('')
    setPhase('saving')
    for (const d of toSave) {
      edit(d.key, { status: 'saving', message: undefined })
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
        edit(d.key, { status: 'saved', message: `${paper.question_count} questions saved${extra}` })
      } catch (e) {
        edit(d.key, { status: 'error', message: (e as Error).message })
      }
    }
    await onSaved()
    setPhase('done')
  }

  const liveDrafts = useMemo(() => (drafts ?? []).filter((d) => d.pages.length > 0 || !d.status), [drafts])

  if (phase === 'reading') {
    return (
      <div className="batch">
        <div className="batch-head">
          <div>
            <h3>
              Reading photo {Math.min(readCount + 1, photos.length)} of {photos.length}…
            </h3>
            <p className="muted small">Each photo takes a few seconds. Nothing is saved until you confirm.</p>
          </div>
        </div>
        <div className="progress">
          <div className="progress-fill" style={{ width: `${(readCount / photos.length) * 100}%` }} />
        </div>
        <div className="thumb-strip">
          {photos.map((p, i) => (
            <div key={i} className={`thumb small ${p.status}`}>
              <img src={p.url} alt={`Photo ${i + 1}`} />
              <span className="thumb-n">{i + 1}</span>
            </div>
          ))}
        </div>
      </div>
    )
  }

  const draftOptions = liveDrafts.map((d, n) => ({ key: d.key, name: d.label || `Paper ${n + 1}` }))

  return (
    <div className="batch">
      <div className="batch-head">
        <div>
          <h3>
            {liveDrafts.length === 1 ? 'Found 1 paper' : `Found ${liveDrafts.length} papers`} in {photos.length} photo
            {photos.length === 1 ? '' : 's'}
          </h3>
          <p className="muted small">
            A photo with an exam header starts a paper; the others join the paper whose question numbers they continue. Check the
            year and the photos marked <span className="badge due">Check</span>, then save.
          </p>
        </div>
        {phase !== 'saving' && (
          <button className="btn ghost small" onClick={onClose}>
            {phase === 'done' ? 'Close' : 'Cancel'}
          </button>
        )}
      </div>

      {error && <div className="alert error">{error}</div>}

      {liveDrafts.map((d, n) => (
        <div key={d.key} className={`batch-paper ${d.status ?? ''}`}>
          <div className="batch-paper-head">
            <span className="paper-n">Paper {n + 1}</span>
            <label className="field">
              <span>Exam year</span>
              <input
                className="year-input"
                value={d.year}
                maxLength={4}
                inputMode="numeric"
                placeholder="2026"
                disabled={phase !== 'review' || d.status === 'saved'}
                onChange={(e) => edit(d.key, { year: e.target.value.replace(/\D/g, '') })}
              />
            </label>
            <label className="field grow">
              <span>Label</span>
              <input
                value={d.label}
                placeholder="End-Sem 2026"
                disabled={phase !== 'review' || d.status === 'saved'}
                onChange={(e) => edit(d.key, { label: e.target.value })}
              />
            </label>
            {d.status && <span className={`status ${d.status === 'saved' ? 'done' : d.status}`}>{d.status === 'saving' ? 'Saving…' : d.message}</span>}
          </div>
          {d.pages.length === 0 ? (
            <p className="muted small">No photos left in this paper; it won't be saved.</p>
          ) : (
            <div className="thumb-grid">
              {d.pages.map((photo, pos) => (
                <PhotoTile
                  key={photo}
                  index={photo}
                  photo={photos[photo]}
                  disabled={phase !== 'review' || d.status === 'saved'}
                  options={draftOptions.filter((o) => o.key !== d.key)}
                  onMove={(t) => moveTo(photo, t)}
                  onLeft={pos > 0 ? () => shift(d.key, pos, -1) : undefined}
                  onRight={pos < d.pages.length - 1 ? () => shift(d.key, pos, 1) : undefined}
                />
              ))}
            </div>
          )}
        </div>
      ))}

      {skipped.length > 0 && (
        <div className="batch-paper skipped">
          <div className="batch-paper-head">
            <span className="paper-n">Not used</span>
            <span className="muted small">Repeat shots and unreadable photos. Move one into a paper if it's needed.</span>
          </div>
          <div className="thumb-grid">
            {skipped.map((photo) => (
              <PhotoTile
                key={photo}
                index={photo}
                photo={photos[photo]}
                disabled={phase !== 'review'}
                options={draftOptions}
                skipped
                onMove={(t) => moveTo(photo, t)}
              />
            ))}
          </div>
        </div>
      )}

      {phase !== 'done' && (
        <div className="row gap wrap">
          <button className="btn primary" disabled={phase !== 'review' || !toSave.length || missingYear} onClick={saveAll}>
            {phase === 'saving' ? 'Saving…' : `Save ${toSave.length} paper${toSave.length === 1 ? '' : 's'}`}
          </button>
          {missingYear && <span className="muted small">Enter the exam year for every paper.</span>}
        </div>
      )}
    </div>
  )
}

function PhotoTile({
  index,
  photo,
  options,
  disabled,
  skipped = false,
  onMove,
  onLeft,
  onRight,
}: {
  index: number
  photo: Photo
  options: { key: number; name: string }[]
  disabled: boolean
  skipped?: boolean
  onMove: (target: number) => void
  onLeft?: () => void
  onRight?: () => void
}) {
  const info = photo.info
  const firstLine =
    (photo.read?.text ?? '').split('\n').find((l) => l.trim().length > 12 && !l.startsWith('[[FIG')) ?? ''
  const qs =
    info?.first_q != null ? (info.last_q && info.last_q !== info.first_q ? `Q${info.first_q}–${info.last_q}` : `Q${info.first_q}`) : ''
  let note = ''
  if (photo.status === 'error') note = photo.error ?? 'Could not read'
  else if (skipped && info?.duplicate_of != null) note = 'Repeat shot'
  else if (skipped) note = 'Removed'

  return (
    <div className={`thumb ${skipped ? 'is-skipped' : ''}`}>
      <a href={photo.url} target="_blank" rel="noreferrer" title="Open full size">
        <img src={photo.url} alt={`Photo ${index + 1}`} />
      </a>
      <span className="thumb-n">{index + 1}</span>
      <div className="thumb-body">
        <div className="thumb-tags">
          {info?.is_header && <span className="badge every">First page</span>}
          {qs && <span className="chip">{qs}</span>}
          {(photo.read?.figures?.length ?? 0) > 0 && (
            <span className="chip" title="Diagrams cut out and kept with their questions">
              {photo.read!.figures!.length} diagram{photo.read!.figures!.length === 1 ? '' : 's'}
            </span>
          )}
          {info?.guessed && !skipped && <span className="badge due">Check</span>}
          {note && <span className="badge fading">{note}</span>}
        </div>
        {firstLine && <p className="thumb-text">{firstLine}</p>}
        <div className="thumb-actions">
          {onLeft && (
            <button className="link" onClick={onLeft} disabled={disabled} aria-label="Move earlier">
              ←
            </button>
          )}
          {onRight && (
            <button className="link" onClick={onRight} disabled={disabled} aria-label="Move later">
              →
            </button>
          )}
          <select
            value=""
            disabled={disabled || photo.status === 'error'}
            onChange={(e) => onMove(Number(e.target.value))}
            aria-label="Move photo"
          >
            <option value="" disabled>
              Move to…
            </option>
            {options.map((o) => (
              <option key={o.key} value={o.key}>
                {o.name}
              </option>
            ))}
            <option value={NEW}>New paper</option>
            {!skipped && <option value={SKIP}>Don't use</option>}
          </select>
        </div>
      </div>
    </div>
  )
}
