import { useState, type FormEvent } from 'react'
import { api, photosAllowed } from '../api'
import { navigate } from '../App'
import Icon from '../components/Icon'
import InstallApp from '../components/InstallApp'
import { Disclaimer } from '../components/common'
import type { Subject } from '../types'

const steps = () => [
  {
    n: '01',
    title: 'Upload papers',
    text: photosAllowed()
      ? 'Drop in 4–10 years of PDFs. Scans and photos work too, through OCR.'
      : 'Drop in 4–10 years of question papers as PDFs.',
  },
  { n: '02', title: 'Add the syllabus', text: 'Optional. It turns keyword groups into your real topic names.' },
  { n: '03', title: 'See the patterns', text: 'Top topics, rising ones, repeats, and what might be due this year.' },
]

export default function Home({
  subjects,
  startCreating,
  onCreated,
}: {
  subjects: Subject[] | null
  startCreating: boolean
  onCreated: () => Promise<void>
}) {
  const [creating, setCreating] = useState(startCreating)
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function create(e: FormEvent) {
    e.preventDefault()
    if (!name.trim()) return
    setError('')
    setBusy(true)
    try {
      const s = await api.createSubject({ name, code })
      await onCreated()
      navigate(`/s/${s.id}/papers`)
    } catch (err) {
      setError((err as Error).message)
      setBusy(false)
    }
  }

  const totalPapers = (subjects ?? []).reduce((a, s) => a + s.paper_count, 0)
  const totalQuestions = (subjects ?? []).reduce((a, s) => a + s.question_count, 0)

  return (
    <div className="stack-lg">
      <section className="hero">
        <div className="hero-glow" aria-hidden="true" />
        <span className="kicker">Previous year question analysis</span>
        <h1>
          See what your exam <span className="grad-text">keeps asking.</span>
        </h1>
        <p>
          PYQ Lens reads every question from past papers, groups them by topic, and shows what comes up most, what is rising,
          what repeats word for word, and what might be due next.
        </p>
        <div className="hero-actions">
          <button className="btn primary lg" onClick={() => setCreating(true)}>
            <Icon name="plus" size={18} /> New subject
          </button>
          <InstallApp />
          {subjects && subjects.length > 0 && (
            <div className="hero-stats">
              <div>
                <strong>{subjects.length}</strong>
                <span>Subjects</span>
              </div>
              <div>
                <strong>{totalPapers}</strong>
                <span>Papers</span>
              </div>
              <div>
                <strong>{totalQuestions}</strong>
                <span>Questions</span>
              </div>
            </div>
          )}
        </div>
      </section>

      <Disclaimer />

      {creating && (
        <form className="panel create-form" onSubmit={create}>
          <div className="panel-head">
            <h2>New subject</h2>
            <button type="button" className="icon-btn" onClick={() => setCreating(false)} aria-label="Close">
              <Icon name="close" size={16} />
            </button>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Subject name</span>
              <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="Operating Systems" required />
            </label>
            <label className="field">
              <span>
                Code <em>optional</em>
              </span>
              <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="CS301" />
            </label>
            <button className="btn primary" type="submit" disabled={busy || !name.trim()}>
              {busy ? 'Creating…' : 'Create and upload papers'}
            </button>
          </div>
          {error && <div className="alert error">{error}</div>}
        </form>
      )}

      <section>
        <div className="section-title">
          <h2>Your subjects</h2>
        </div>
        {subjects === null ? (
          <p className="muted">Loading…</p>
        ) : subjects.length === 0 ? (
          <div className="panel empty">
            <h3>No subjects yet</h3>
            <p>Create a subject, then upload a few years of its question papers.</p>
            <button className="btn primary" onClick={() => setCreating(true)}>
              <Icon name="plus" size={16} /> New subject
            </button>
          </div>
        ) : (
          <div className="subject-grid">
            {subjects.map((s) => (
              <a key={s.id} className="subject-card" href={`#/s/${s.id}`}>
                <div className="subject-top">
                  <span className="code-tag">{s.code || 'SUBJECT'}</span>
                  <span className="arrow">→</span>
                </div>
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
            <button className="subject-card add" onClick={() => setCreating(true)}>
              <Icon name="plus" size={22} />
              <span>Add a subject</span>
            </button>
          </div>
        )}
      </section>

      <section>
        <div className="section-title">
          <h2>How it works</h2>
        </div>
        <div className="steps">
          {steps().map((s) => (
            <div key={s.n} className="step">
              <span className="step-n">{s.n}</span>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
