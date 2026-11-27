import type { Analysis, AnalysisQuestion, TopicStat } from '../types'

export const pct = (x: number) => `${Math.round(x * 100)}%`

export function paperLabel(analysis: Analysis, paperId: number): string {
  const p = analysis.papers.find((x) => x.id === paperId)
  return p ? p.label || String(p.year) : '?'
}

export function TopicBadges({ topic, total }: { topic: TopicStat; total: number }) {
  return (
    <span className="badges">
      {topic.papers_appeared === total && total >= 2 && <span className="badge solid">Every paper</span>}
      {topic.due && (
        <span className="badge due" title="Usually asked, but missing from the latest paper">
          Due
        </span>
      )}
      {topic.trend === 'rising' && (
        <span className="badge rising" title="Appears more in recent papers">
          ↑ Rising
        </span>
      )}
      {topic.trend === 'fading' && (
        <span className="badge fading" title="Appears less in recent papers">
          ↓ Fading
        </span>
      )}
      {topic.count === 0 && <span className="badge muted-badge">Never asked</span>}
    </span>
  )
}

export function Bar({ value, max = 1, label }: { value: number; max?: number; label?: string }) {
  const w = max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0
  return (
    <div className="bar" aria-label={label}>
      <div className="bar-fill" style={{ width: `${w}%` }} />
    </div>
  )
}

export function QuestionItem({ q, analysis, showTopic = false }: { q: AnalysisQuestion; analysis: Analysis; showTopic?: boolean }) {
  return (
    <li className="q-item">
      <span className="chip">{paperLabel(analysis, q.paper_id)}</span>
      <span className="q-num">Q{q.number}</span>
      <span className="q-text">{q.text}</span>
      <span className="q-meta">
        {q.marks != null && <span className="muted small">{q.marks} marks</span>}
        <span className="type-tag">{q.type}</span>
        {showTopic && <span className="muted small">{q.topic}</span>}
      </span>
    </li>
  )
}
