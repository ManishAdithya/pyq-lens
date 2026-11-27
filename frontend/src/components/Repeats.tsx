import { useMemo } from 'react'
import type { Analysis } from '../types'
import { QuestionItem } from './common'

export default function Repeats({ analysis }: { analysis: Analysis }) {
  const byId = useMemo(() => new Map(analysis.questions.map((q) => [q.id, q])), [analysis.questions])

  if (!analysis.repeats.length) {
    return (
      <div className="empty card">
        <h3>No repeated questions found</h3>
        <p>No question has been asked in near-identical wording across papers yet.</p>
      </div>
    )
  }

  return (
    <div className="stack">
      <p className="muted small">
        Questions asked in almost the same words in different papers. These are the cheapest marks to prepare for.
      </p>
      {analysis.repeats.map((g, i) => {
        const qs = g.question_ids.map((id) => byId.get(id)).filter((q) => q !== undefined)
        return (
          <section key={i} className="card">
            <div className="row space-between wrap">
              <h3>
                Asked in {g.times} of {analysis.paper_count} papers
              </h3>
              <span className="muted small">{g.topic}</span>
            </div>
            <ul className="q-list">
              {qs.map((q) => (
                <QuestionItem key={q.id} q={q} analysis={analysis} />
              ))}
            </ul>
          </section>
        )
      })}
    </div>
  )
}
