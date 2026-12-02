import { useMemo } from 'react'
import {
  NEW,
  SKIP,
  closeBatch,
  editDraft,
  movePhoto,
  saveBatch,
  shiftPhoto,
  useBatch,
  type Photo,
} from '../batchStore'

/**
 * A pile of phone photos, or PDFs that may hold several exams -> papers.
 * 1. read every photo / PDF page (OCR where needed) with visible progress,
 * 2. ask the server which pages belong together (exam header = new paper,
 *    numbering continues a paper, repeat shots skipped; a PDF keeps its page
 *    order and is only cut where a new exam starts),
 * 3. let the user check and fix that with thumbnails, then save each paper.
 *
 * The state lives in batchStore, so leaving this screen mid-way loses nothing.
 */
export default function PhotoBatch({ subjectId, onSaved }: { subjectId: number; onSaved: () => Promise<void> }) {
  const batch = useBatch(subjectId)
  const drafts = batch?.drafts ?? null
  const liveDrafts = useMemo(() => (drafts ?? []).filter((d) => d.pages.length > 0 || !d.status), [drafts])
  if (!batch) return null
  const { photos, skipped, phase, error } = batch
  const noun = photos.length && photos.every((p) => !p.pdf) ? 'photo' : 'page'
  const plural = (n: number) => `${n} ${noun}${n === 1 ? '' : 's'}`
  const readCount = photos.filter((p) => p.status === 'read' || p.status === 'error').length
  const toSave = (drafts ?? []).filter((d) => d.pages.length > 0 && d.status !== 'saved')
  const missingYear = toSave.some((d) => !/^\d{4}$/.test(d.year))
  const moveTo = (photo: number, target: number) => movePhoto(subjectId, photo, target)
  const shift = (key: number, pos: number, dir: -1 | 1) => shiftPhoto(subjectId, key, pos, dir)
  const edit = (key: number, patch: Parameters<typeof editDraft>[2]) => editDraft(subjectId, key, patch)
  const saveAll = () => saveBatch(subjectId, onSaved)
  const onClose = () => {
    if (phase !== 'done' && !window.confirm(`Discard these ${noun}s? Papers you haven't saved will be lost.`)) return
    closeBatch(subjectId)
  }

  if (phase === 'opening') {
    return (
      <div className="batch">
        <div className="batch-head">
          <div>
            <h3>Opening {batch.opening || 'the PDF'}…</h3>
            <p className="muted small">Making a preview of each page, so you can check which exam each one belongs to.</p>
          </div>
        </div>
        <div className="progress">
          <div className="progress-fill indeterminate" />
        </div>
      </div>
    )
  }

  if (phase === 'reading') {
    return (
      <div className="batch">
        <div className="batch-head">
          <div>
            <h3>
              Reading {noun} {Math.min(readCount + 1, photos.length)} of {photos.length}…
            </h3>
            <p className="muted small">
              Photos and scanned pages take a few seconds each. You can switch to other sections meanwhile; reading carries on
              and nothing is saved until you confirm.
            </p>
          </div>
        </div>
        <div className="progress">
          <div className="progress-fill" style={{ width: `${(readCount / photos.length) * 100}%` }} />
        </div>
        <div className="thumb-strip">
          {photos.map((p, i) => (
            <div key={i} className={`thumb small ${p.status}`}>
              <img src={p.url} alt={tileName(p, i)} />
              <span className="thumb-n" title={tileName(p, i)}>
                {p.pdf ? p.pdf.page + 1 : i + 1}
              </span>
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
            {liveDrafts.length === 1 ? 'Found 1 paper' : `Found ${liveDrafts.length} papers`} in {plural(photos.length)}
          </h3>
          <p className="muted small">
            A page with an exam header starts a paper. A PDF whose pages are in order is split wherever a new exam begins;
            photos and jumbled scans join the paper whose question numbers they continue. Check the year and the pages
            marked{' '}
            <span className="badge due">Check</span>, then save.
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
            <p className="muted small">No {noun}s left in this paper; it won't be saved.</p>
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
            <span className="muted small">Repeat shots and unreadable pages. Move one into a paper if it's needed.</span>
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
        <img src={photo.url} alt={tileName(photo, index)} />
      </a>
      <span
        className="thumb-n"
        title={photo.pdf ? `Page ${photo.pdf.page + 1} of ${photo.pdf.pages} in ${photo.name}` : 'Its place in the order you uploaded the photos'}
      >
        {tileName(photo, index)}
      </span>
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
            aria-label="Move page"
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

function tileName(photo: Photo, index: number): string {
  if (!photo.pdf) return `Photo ${index + 1}`
  const name = photo.name.replace(/\.pdf$/i, '')
  return `p${photo.pdf.page + 1} · ${name.length > 14 ? `${name.slice(0, 13)}…` : name}`
}
