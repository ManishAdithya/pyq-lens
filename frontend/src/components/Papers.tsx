import { useCallback, useEffect, useRef, useState } from 'react'
import { api, photosAllowed, uploadAccept } from '../api'
import { LOCAL_GUIDE } from './HostedNotice'
import type { Paper, Question } from '../types'
import { hasUnsaved, startBatch, useBatch } from '../batchStore'
import PhotoBatch from './PhotoBatch'
import { Figures } from './common'

interface Pending {
  file: File
  year: string
  label: string
  status: 'waiting' | 'uploading' | 'done' | 'error'
  message?: string
}

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
const IMAGE_RE = /\.(png|jpe?g|webp|tiff?|bmp|heic)$/i

const isImage = (f: File) => IMAGE_RE.test(f.name) || f.type.startsWith('image/')

// "OS_May_2023_endsem.pdf" -> year 2023, label "May 2023".
// Dates that cameras and WhatsApp put in file names ("WhatsApp Image 2026-11-27",
// "IMG_20261127_101500") are when the photo was taken, not the exam year, so
// they are removed before guessing.
function guessFromName(name: string): { year: string; label: string } {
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

export default function Papers({
  subjectId,
  onChange,
  incoming,
  onIncomingTaken,
  hasSyllabus = true,
}: {
  subjectId: number
  onChange: () => Promise<void>
  // No syllabus yet: suggest adding one, since it decides how good the topics are.
  hasSyllabus?: boolean
  // Files picked with the "Upload papers" button in the page header.
  incoming?: { id: number; files: File[] } | null
  // Called once those files are in the list, so the page forgets them and
  // they don't come back every time this tab is opened again.
  onIncomingTaken?: () => void
}) {
  const [papers, setPapers] = useState<Paper[] | null>(null)
  const [pending, setPending] = useState<Pending[]>([])
  const batch = useBatch(subjectId)
  const [error, setError] = useState('')
  const [notices, setNotices] = useState<string[]>([])
  const [pasteOpen, setPasteOpen] = useState(false)
  const [openPaper, setOpenPaper] = useState<number | null>(null)
  const [dragging, setDragging] = useState(false)
  // The shared website takes PDFs only; photos picked there are listed here.
  const photos = photosAllowed()
  const [refused, setRefused] = useState<string[]>([])
  const inputRef = useRef<HTMLInputElement>(null)

  const load = useCallback(async () => {
    try {
      setPapers(await api.papers(subjectId))
    } catch (e) {
      setError((e as Error).message)
    }
  }, [subjectId])

  useEffect(() => {
    load()
  }, [load])

  const lastIncoming = useRef<number | null>(null)
  useEffect(() => {
    if (incoming && incoming.id !== lastIncoming.current) {
      lastIncoming.current = incoming.id
      addFiles(incoming.files)
      onIncomingTaken?.()
    }
  }, [incoming]) // eslint-disable-line react-hooks/exhaustive-deps

  function addFiles(files: FileList | File[]) {
    // Name order = capture order for phone photos, which is usually page order.
    const added = Array.from(files).sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }))
    const images = added.filter(isImage)
    const others = added.filter((f) => !isImage(f))
    setRefused(photos ? [] : images.map((f) => f.name))
    if (images.length && photos) {
      // Photos go through "read, sort into papers, review". A new pick replaces
      // an unsaved batch (after asking), so the screen never mixes two piles.
      if (
        hasUnsaved(batch) &&
        !window.confirm('You have photos that are not saved yet. Replace them with the new ones?')
      ) {
        return
      }
      startBatch(subjectId, images)
    }
    if (others.length) {
      const list = others.map((file) => ({ file, ...guessFromName(file.name), status: 'waiting' as const }))
      setPending((p) => [...p.filter((x) => x.status !== 'done'), ...list])
    }
  }

  function update(i: number, patch: Partial<Pending>) {
    setPending((p) => p.map((x, j) => (j === i ? { ...x, ...patch } : x)))
  }

  async function uploadAll() {
    setError('')
    setNotices([])
    const found: string[] = []
    for (let i = 0; i < pending.length; i++) {
      const item = pending[i]
      if (item.status === 'done') continue
      if (!/^\d{4}$/.test(item.year)) {
        update(i, { status: 'error', message: 'Enter the year' })
        continue
      }
      update(i, { status: 'uploading', message: undefined })
      const form = new FormData()
      form.append('file', item.file)
      form.append('year', item.year)
      form.append('label', item.label || item.year)
      try {
        const paper = await api.uploadPaper(subjectId, form)
        update(i, { status: 'done', message: `${paper.question_count} questions found${paper.ocr_used ? ' (OCR)' : ''}` })
        paper.warnings?.forEach((w) => found.push(`${item.file.name}: ${w}`))
      } catch (e) {
        update(i, { status: 'error', message: (e as Error).message })
      }
    }
    setNotices(found)
    await load()
    await onChange()
  }

  async function removePaper(p: Paper) {
    if (!window.confirm(`Delete the ${p.label} paper and its ${p.question_count} questions?`)) return
    try {
      await api.deletePaper(p.id)
      await load()
      await onChange()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const busy = pending.some((p) => p.status === 'uploading')
  const toUpload = pending.filter((p) => p.status !== 'done').length

  return (
    <div className="stack">
      {error && <div className="alert error">{error}</div>}

      <section className="card stack">
        <h2>Add papers</h2>
        {!hasSyllabus && (
          <div className="alert info syllabus-tip" role="note">
            <span>
              <strong>Tip:</strong> set the syllabus in the Syllabus section to make the topics and results more accurate.
            </span>
            <a href={`#/s/${subjectId}/syllabus`}>Add the syllabus →</a>
          </div>
        )}
        <div
          className={dragging ? 'dropzone over' : 'dropzone'}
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
          onClick={() => inputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && inputRef.current?.click()}
        >
          {photos ? (
            <>
              <strong>Drop PDFs or photos here, or click to choose</strong>
              <span className="muted small">
                Photos of several papers at once are fine: they are read and sorted into papers for you to check. PDFs and
                .txt files too, up to 15 MB each.
              </span>
            </>
          ) : (
            <>
              <strong>Drop PDFs here, or click to choose</strong>
              <span className="muted small">
                One PDF per paper, up to 15 MB each (.txt files work too). Photos aren't accepted on this website because
                each one takes 20–40 seconds to read here.
              </span>
            </>
          )}
          <input
            ref={inputRef}
            type="file"
            multiple
            accept={uploadAccept()}
            hidden
            onChange={(e) => {
              if (e.target.files) addFiles(e.target.files)
              e.target.value = ''
            }}
          />
        </div>

        {refused.length > 0 && (
          <div className="alert warn" role="alert">
            <strong>
              {refused.length === 1 ? `${refused[0]} is a photo` : `${refused.length} photos were skipped`}.
            </strong>{' '}
            This website takes PDFs only, because each photo takes 20–40 seconds to read here. Save the paper as a PDF, or{' '}
            <a href={LOCAL_GUIDE} target="_blank" rel="noreferrer">
              run PYQ Lens on your own computer
            </a>
            , where photos take about 5–10 seconds.
          </div>
        )}

        {batch && (
          <PhotoBatch
            subjectId={subjectId}
            onSaved={async () => {
              await load()
              await onChange()
            }}
          />
        )}

        {pending.length > 0 && (
          <>
            <table className="table compact">
              <thead>
                <tr>
                  <th>File</th>
                  <th>Year</th>
                  <th>Label</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {pending.map((p, i) => (
                  <tr key={i}>
                    <td className="filename">{p.file.name}</td>
                    <td>
                      <input
                        className="year-input"
                        value={p.year}
                        inputMode="numeric"
                        maxLength={4}
                        disabled={p.status === 'done' || busy}
                        onChange={(e) => update(i, { year: e.target.value.replace(/\D/g, ''), status: 'waiting' })}
                        aria-label="Year"
                      />
                    </td>
                    <td>
                      <input
                        value={p.label}
                        placeholder="May 2023"
                        disabled={p.status === 'done' || busy}
                        onChange={(e) => update(i, { label: e.target.value })}
                        aria-label="Label"
                      />
                    </td>
                    <td className={`status ${p.status}`}>
                      {p.status === 'uploading' ? 'Reading…' : p.message ?? ''}
                      {p.status === 'waiting' && (
                        <button className="link" onClick={() => setPending((x) => x.filter((_, j) => j !== i))}>
                          Remove
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="row gap">
              <button className="btn primary" disabled={busy || toUpload === 0} onClick={uploadAll}>
                {busy ? 'Reading…' : `Upload ${toUpload} paper${toUpload === 1 ? '' : 's'}`}
              </button>
              {!busy && (
                <button className="btn" onClick={() => setPending([])}>
                  Clear
                </button>
              )}
            </div>
          </>
        )}

        {notices.map((n, i) => (
          <div key={i} className="alert warn">
            {n}
          </div>
        ))}

        <button className="link left" onClick={() => setPasteOpen((x) => !x)}>
          {pasteOpen ? 'Hide' : 'No PDF? Paste the question text instead'}
        </button>
        {pasteOpen && (
          <PasteForm
            subjectId={subjectId}
            onDone={async () => {
              await load()
              await onChange()
            }}
          />
        )}
      </section>

      <section className="card">
        <h2>Uploaded papers</h2>
        <p className="muted small">
          Open a paper to check how it was split into questions. Fix anything the reader got wrong, because the analysis is only as
          good as these questions.
        </p>
        {papers === null ? (
          <p className="muted">Loading…</p>
        ) : papers.length === 0 ? (
          <p className="muted">No papers yet.</p>
        ) : (
          <ul className="paper-list">
            {papers.map((p) => (
              <li key={p.id}>
                <div className="paper-row">
                  <button className="paper-toggle" onClick={() => setOpenPaper(openPaper === p.id ? null : p.id)}>
                    <span className="caret">{openPaper === p.id ? '▾' : '▸'}</span>
                    <strong>{p.label}</strong>
                    <span className="muted small">
                      {p.question_count} questions
                      {p.filename && ` · ${p.filename}`}
                      {p.ocr_used && ' · OCR'}
                    </span>
                    {p.question_count === 0 && <span className="badge due">No questions found</span>}
                  </button>
                  <button className="btn ghost danger small" onClick={() => removePaper(p)}>
                    Delete
                  </button>
                </div>
                {openPaper === p.id && (
                  <QuestionEditor
                    paperId={p.id}
                    onChange={async () => {
                      await load()
                      await onChange()
                    }}
                  />
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

function PasteForm({ subjectId, onDone }: { subjectId: number; onDone: () => Promise<void> }) {
  const [text, setText] = useState('')
  const [year, setYear] = useState('')
  const [label, setLabel] = useState('')
  const [msg, setMsg] = useState<{ kind: string; text: string } | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit() {
    if (!/^\d{4}$/.test(year)) return setMsg({ kind: 'error', text: 'Enter the year (e.g. 2023).' })
    setBusy(true)
    setMsg(null)
    const form = new FormData()
    form.append('text', text)
    form.append('year', year)
    form.append('label', label || year)
    try {
      const p = await api.uploadPaper(subjectId, form)
      setMsg({ kind: p.question_count ? 'success' : 'warn', text: `${p.question_count} questions found.` })
      setText('')
      await onDone()
    } catch (e) {
      setMsg({ kind: 'error', text: (e as Error).message })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <div className="row gap wrap">
        <label className="inline">
          Year
          <input className="year-input" value={year} maxLength={4} onChange={(e) => setYear(e.target.value.replace(/\D/g, ''))} />
        </label>
        <label className="inline">
          Label
          <input value={label} placeholder="Dec 2022" onChange={(e) => setLabel(e.target.value)} />
        </label>
      </div>
      <textarea
        rows={10}
        className="mono"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={'1. Explain paging with a neat diagram. [10]\n2. a) What is a deadlock? [4]\nb) Explain the Banker\'s algorithm. [6]'}
      />
      <div className="row gap">
        <button className="btn primary" disabled={busy || !text.trim()} onClick={submit}>
          {busy ? 'Reading…' : 'Add paper'}
        </button>
      </div>
      {msg && <div className={`alert ${msg.kind}`}>{msg.text}</div>}
    </div>
  )
}

function QuestionEditor({ paperId, onChange }: { paperId: number; onChange: () => Promise<void> }) {
  const [questions, setQuestions] = useState<Question[] | null>(null)
  const [editing, setEditing] = useState<number | null>(null)
  const [draft, setDraft] = useState({ number: '', text: '', marks: '' })
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setQuestions(await api.questions(paperId))
  }, [paperId])

  useEffect(() => {
    load().catch((e) => setError(e.message))
  }, [load])

  function startEdit(q: Question | null) {
    setEditing(q ? q.id : -1)
    setDraft({ number: q?.number ?? '', text: q?.text ?? '', marks: q?.marks != null ? String(q.marks) : '' })
  }

  async function save() {
    const marks = draft.marks.trim() === '' ? null : Number(draft.marks)
    if (marks !== null && Number.isNaN(marks)) return setError('Marks must be a number.')
    if (!draft.text.trim()) return setError('Question text is empty.')
    setError('')
    try {
      if (editing === -1) await api.addQuestion(paperId, { number: draft.number, text: draft.text, marks })
      else if (editing !== null) await api.updateQuestion(editing, { number: draft.number, text: draft.text, marks })
      setEditing(null)
      await load()
      await onChange()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function remove(q: Question) {
    try {
      await api.deleteQuestion(q.id)
      await load()
      await onChange()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  if (!questions) return <p className="muted small pad">Loading…</p>

  const form = (
    <div className="q-edit">
      <div className="row gap">
        <input className="num-input" placeholder="No." value={draft.number} onChange={(e) => setDraft({ ...draft, number: e.target.value })} />
        <input className="num-input" placeholder="Marks" value={draft.marks} onChange={(e) => setDraft({ ...draft, marks: e.target.value })} />
      </div>
      <textarea rows={3} autoFocus value={draft.text} onChange={(e) => setDraft({ ...draft, text: e.target.value })} />
      <div className="row gap">
        <button className="btn primary small" onClick={save}>
          Save
        </button>
        <button className="btn small" onClick={() => setEditing(null)}>
          Cancel
        </button>
      </div>
    </div>
  )

  return (
    <div className="q-editor">
      {error && <div className="alert error">{error}</div>}
      <ul className="q-list">
        {questions.map((q) =>
          editing === q.id ? (
            <li key={q.id}>{form}</li>
          ) : (
            <li key={q.id} className="q-item">
              <span className="q-num">Q{q.number}</span>
              <span className="q-text">
                {q.context && <span className="muted small block">{q.context}</span>}
                {q.text}
                <Figures ids={q.figures} />
              </span>
              <span className="q-meta">
                {q.marks != null ? <span className="muted small">{q.marks} marks</span> : <span className="muted small">no marks</span>}
                <button className="link" onClick={() => startEdit(q)}>
                  Edit
                </button>
                <button className="link danger" onClick={() => remove(q)}>
                  Delete
                </button>
              </span>
            </li>
          ),
        )}
      </ul>
      {editing === -1 ? form : (
        <button className="btn small" onClick={() => startEdit(null)}>
          + Add a question it missed
        </button>
      )}
    </div>
  )
}
