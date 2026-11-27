import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../api'
import { navigate } from '../App'
import type { Subject } from '../types'

export default function Home() {
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [creating, setCreating] = useState(false)
  const [name, setName] = useState('')
  const [code, setCode] = useState('')

  useEffect(() => {
    api.subjects().then(setSubjects).catch((e) => setError(e.message))
  }, [])

  async function create(e: FormEvent) {
    e.preventDefault()
    if (!name.trim()) return
    setError('')
    try {
      const s = await api.createSubject({ name, code })
      navigate(`/s/${s.id}/papers`)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const q = query.trim().toLowerCase()
  const shown = (subjects ?? []).filter(
    (s) => !q || s.name.toLowerCase().includes(q) || s.code.toLowerCase().includes(q),
  )

  return (
    <>
      <section className="hero">
        <div className="eyebrow">Previous year question analysis</div>
        <h1>Know what your exam will ask.</h1>
        <p>
          Upload previous year question papers. PYQ Lens reads every question, groups them by topic, and shows
          what comes up most, what's rising, what repeats word for word, and what's overdue.
        </p>
      </section>

      {error && <div className="alert error">{error}</div>}

      <div className="toolbar">
        <input
          className="search"
          placeholder="Search subjects…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search subjects"
        />
        {!creating && (
          <button className="btn primary" onClick={() => setCreating(true)}>
            + New subject
          </button>
        )}
      </div>

      {creating && (
        <form className="card form-inline" onSubmit={create}>
          <label>
            Subject name
            <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="Operating Systems" required />
          </label>
          <label>
            Code <span className="muted">(optional)</span>
            <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="CS301" />
          </label>
          <div className="row gap">
            <button className="btn primary" type="submit">
              Create
            </button>
            <button className="btn" type="button" onClick={() => setCreating(false)}>
              Cancel
            </button>
          </div>
        </form>
      )}

      {subjects === null && !error && <p className="muted">Loading…</p>}
      {subjects && subjects.length === 0 && !creating && (
        <div className="empty card">
          <h3>No subjects yet</h3>
          <p>Create a subject, then upload a few years of its question papers.</p>
        </div>
      )}

      <div className="grid">
        {shown.map((s) => (
          <a key={s.id} className="card subject-card" href={`#/s/${s.id}`}>
            <div className="eyebrow">{s.code || 'Subject'}</div>
            <div className="subject-name">{s.name}</div>
            <div className="subject-meta">
              <div>
                <strong>{s.paper_count}</strong>
                <span>Papers</span>
              </div>
              <div>
                <strong>{s.question_count}</strong>
                <span>Questions</span>
              </div>
            </div>
          </a>
        ))}
      </div>
    </>
  )
}
