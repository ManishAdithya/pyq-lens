import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { navigate } from '../App'
import Overview from '../components/Overview'
import Papers from '../components/Papers'
import Repeats from '../components/Repeats'
import Syllabus from '../components/Syllabus'
import Topics from '../components/Topics'
import type { Analysis, Subject } from '../types'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'topics', label: 'Topics' },
  { id: 'repeats', label: 'Repeated questions' },
  { id: 'papers', label: 'Papers' },
  { id: 'syllabus', label: 'Syllabus' },
]

export default function SubjectPage({ subjectId, tab }: { subjectId: number; tab: string }) {
  const [subject, setSubject] = useState<Subject | null>(null)
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [error, setError] = useState('')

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

  if (error && !subject) {
    return (
      <div className="alert error">
        {error} <a href="#/">Back to subjects</a>
      </div>
    )
  }
  if (!subject || !analysis) return <p className="muted">Loading…</p>

  const active = TABS.some((t) => t.id === tab) ? tab : 'overview'
  const empty = analysis.question_count === 0

  async function remove() {
    if (!subject) return
    if (!window.confirm(`Delete "${subject.name}" and all its papers? This can't be undone.`)) return
    try {
      await api.deleteSubject(subject.id)
      navigate('/')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <>
      <div className="subject-head">
        <div>
          <a href="#/" className="muted small">
            ← All subjects
          </a>
          <h1>
            {subject.name} {subject.code && <span className="muted code">{subject.code}</span>}
          </h1>
          <p className="muted">
            {analysis.paper_count} papers · {analysis.question_count} questions ·{' '}
            {analysis.mode === 'syllabus' ? 'grouped by your syllabus' : 'topics found automatically'}
          </p>
        </div>
        <button className="btn danger ghost small" onClick={remove}>
          Delete subject
        </button>
      </div>

      <nav className="tabs" role="tablist">
        {TABS.map((t) => (
          <a
            key={t.id}
            role="tab"
            aria-selected={active === t.id}
            className={active === t.id ? 'tab active' : 'tab'}
            href={`#/s/${subjectId}/${t.id}`}
          >
            {t.label}
            {t.id === 'papers' && <span className="pill">{analysis.paper_count}</span>}
            {t.id === 'repeats' && analysis.repeats.length > 0 && <span className="pill">{analysis.repeats.length}</span>}
          </a>
        ))}
      </nav>

      {error && <div className="alert error">{error}</div>}

      {empty && active !== 'papers' && active !== 'syllabus' ? (
        <div className="empty card">
          <h3>No questions yet</h3>
          <p>Upload a few years of question papers to see the patterns. Three or more papers gives useful results.</p>
          <a className="btn primary" href={`#/s/${subjectId}/papers`}>
            Upload papers
          </a>
        </div>
      ) : (
        <>
          {active === 'overview' && <Overview analysis={analysis} subjectId={subjectId} />}
          {active === 'topics' && <Topics analysis={analysis} />}
          {active === 'repeats' && <Repeats analysis={analysis} />}
          {active === 'papers' && <Papers subjectId={subjectId} onChange={reload} />}
          {active === 'syllabus' && (
            <Syllabus
              subject={subject}
              mode={analysis.mode}
              onSaved={async () => {
                await reload()
              }}
            />
          )}
        </>
      )}
    </>
  )
}
