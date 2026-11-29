import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { closeBatch } from '../batchStore'
import { SECTIONS, navigate } from '../App'
import Icon from '../components/Icon'
import Overview from '../components/Overview'
import Papers from '../components/Papers'
import Repeats from '../components/Repeats'
import Syllabus from '../components/Syllabus'
import Topics from '../components/Topics'
import type { Analysis, Subject } from '../types'

export default function SubjectPage({
  subjectId,
  section,
  onSubjectsChanged,
}: {
  subjectId: number
  section: string
  onSubjectsChanged: () => Promise<void>
}) {
  const [subject, setSubject] = useState<Subject | null>(null)
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [error, setError] = useState('')
  const [incoming, setIncoming] = useState<{ id: number; files: File[] } | null>(null)
  const pickerRef = useRef<HTMLInputElement>(null)

  const reload = useCallback(async () => {
    try {
      const a = await api.analysis(subjectId)
      setAnalysis(a)
      setSubject(a.subject)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }, [subjectId])

  useEffect(() => {
    reload()
  }, [reload])

  const afterChange = useCallback(async () => {
    await reload()
    await onSubjectsChanged()
  }, [reload, onSubjectsChanged])

  if (error && !subject) {
    return (
      <div className="alert error">
        {error} <a href="#/">Back to home</a>
      </div>
    )
  }
  if (!subject || !analysis) return <p className="muted">Loading…</p>

  const current = SECTIONS.find((s) => s.id === section) ?? SECTIONS[0]
  const empty = analysis.question_count === 0
  const years = analysis.papers.map((p) => p.year)

  async function remove() {
    if (!subject) return
    if (!window.confirm(`Delete "${subject.name}" and all its papers? This can't be undone.`)) return
    try {
      await api.deleteSubject(subject.id)
      closeBatch(subject.id) // drop any unsaved photos for it too
      await onSubjectsChanged()
      navigate('/')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className="stack-lg">
      <header className="page-head">
        <div>
          <div className="crumbs">
            <a href="#/">Home</a>
            <span>/</span>
            <span>{subject.name}</span>
            <span>/</span>
            <span className="crumb-current">{current.label}</span>
          </div>
          <h1>
            {subject.name}
            {subject.code && <span className="code-tag big">{subject.code}</span>}
          </h1>
          <div className="meta-row">
            <span>{analysis.paper_count} papers</span>
            {years.length > 0 && (
              <span>
                {Math.min(...years)}–{Math.max(...years)}
              </span>
            )}
            <span>{analysis.question_count} questions</span>
            <span className={analysis.mode === 'syllabus' ? 'mode-tag on' : 'mode-tag'}>
              {analysis.mode === 'syllabus' ? 'Syllabus topics' : 'Auto topics'}
            </span>
          </div>
        </div>
        <div className="head-actions">
          <button className="btn primary" onClick={() => pickerRef.current?.click()}>
            <Icon name="upload" size={16} /> Upload papers
          </button>
          <input
            ref={pickerRef}
            type="file"
            multiple
            hidden
            accept=".pdf,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff,.txt"
            onChange={(e) => {
              const files = Array.from(e.target.files ?? [])
              e.target.value = ''
              if (!files.length) return
              setIncoming({ id: Date.now(), files })
              if (current.id !== 'papers') navigate(`/s/${subjectId}/papers`)
            }}
          />
          <button className="icon-btn danger" onClick={remove} aria-label="Delete subject" title="Delete subject">
            <Icon name="trash" size={16} />
          </button>
        </div>
      </header>

      <nav className="seg-nav" aria-label="Sections">
        {SECTIONS.map((s) => (
          <a key={s.id} href={`#/s/${subjectId}/${s.id}`} className={s.id === current.id ? 'active' : ''}>
            {s.label}
            {s.id === 'repeats' && analysis.repeats.length > 0 && <span className="count">{analysis.repeats.length}</span>}
            {s.id === 'papers' && <span className="count">{analysis.paper_count}</span>}
          </a>
        ))}
      </nav>

      {error && <div className="alert error">{error}</div>}

      {empty && current.id !== 'papers' && current.id !== 'syllabus' ? (
        <div className="panel empty">
          <h3>No questions yet</h3>
          <p>Upload a few years of question papers to see the patterns. Four or more papers gives reliable results.</p>
          <button className="btn primary" onClick={() => pickerRef.current?.click()}>
            <Icon name="upload" size={16} /> Upload papers
          </button>
        </div>
      ) : (
        <>
          {current.id === 'overview' && <Overview analysis={analysis} subjectId={subjectId} />}
          {current.id === 'topics' && <Topics analysis={analysis} />}
          {current.id === 'repeats' && <Repeats analysis={analysis} />}
          {current.id === 'papers' && <Papers subjectId={subjectId} onChange={afterChange} incoming={incoming} onIncomingTaken={() => setIncoming(null)} hasSyllabus={subject.syllabus.trim() !== ''} />}
          {current.id === 'syllabus' && <Syllabus subject={subject} mode={analysis.mode} onSaved={afterChange} />}
        </>
      )}
    </div>
  )
}
