import { useEffect, useState } from 'react'
import { api } from '../api'
import type { Analysis, AnalysisQuestion, TopicStat } from '../types'

export const pct = (x: number) => `${Math.round(x * 100)}%`

// Chart palette: eight clearly different hues in a fixed order, checked for
// colour-blind separation and 3:1 contrast on the dark panels. Always assigned
// in this order, never cycled (Donut folds anything past eight into "Other").
export const SERIES = ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#0ca30c', '#9085e9', '#e66767']

export function paperLabel(analysis: Analysis, paperId: number): string {
  const p = analysis.papers.find((x) => x.id === paperId)
  return p ? p.label || String(p.year) : '?'
}

export function TopicBadges({ topic, total }: { topic: TopicStat; total: number }) {
  return (
    <span className="badges">
      {topic.papers_appeared === total && total >= 2 && <span className="badge every">Every paper</span>}
      {topic.due && (
        <span className="badge due" title="Usually asked, but missing from the latest paper">
          Due
        </span>
      )}
      {topic.trend === 'rising' && (
        <span className="badge rising" title="Appears more in recent papers">
          Rising
        </span>
      )}
      {topic.trend === 'fading' && (
        <span className="badge fading" title="Appears less in recent papers">
          Fading
        </span>
      )}
      {topic.count === 0 && (
        <span className="badge fading" title="In the syllabus, not asked in any uploaded paper yet">
          Not asked yet
        </span>
      )}
    </span>
  )
}

/** PYQ Lens shows patterns, not the real paper: said plainly wherever predictions appear. */
export function Disclaimer({ compact = false }: { compact?: boolean }) {
  return (
    <div className={compact ? 'disclaimer compact' : 'disclaimer'} role="note">
      <span className="disclaimer-icon" aria-hidden="true">
        i
      </span>
      <p>
        <strong>These are patterns, not predictions you can bank on.</strong> PYQ Lens only sees past papers, so it can miss
        topics or questions an examiner chooses this time. Use it to prioritise revision <em>after</em> you have prepared the
        whole syllabus, not instead of it.
      </p>
    </div>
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

/** One small column per paper: height = marks from this topic in that paper. */
export function Spark({ values, labels }: { values: number[]; labels: string[] }) {
  const max = Math.max(1, ...values)
  return (
    <div className="spark" aria-label="Marks per paper">
      {values.map((v, i) => (
        <span
          key={i}
          className={v > 0 ? 'spark-col on' : 'spark-col'}
          style={{ height: `${v > 0 ? 20 + (v / max) * 80 : 12}%` }}
          title={`${labels[i]}: ${v} marks`}
        />
      ))}
    </div>
  )
}

export interface Slice {
  label: string
  value: number
  color: string
}

/** Largest first, one SERIES colour each; past seven, the rest share one grey "Other" slice. */
export function toSlices(counts: Record<string, number>): Slice[] {
  const sorted = Object.entries(counts).sort((a, b) => b[1] - a[1])
  const keep = sorted.length > SERIES.length ? SERIES.length - 1 : SERIES.length
  const named = sorted.filter(([label]) => label !== 'Other').slice(0, keep)
  const rest = sorted.filter((entry) => !named.includes(entry)).reduce((a, [, v]) => a + v, 0)
  const slices = named.map(([label, value], i) => ({ label, value, color: SERIES[i] }))
  if (rest) slices.push({ label: 'Other', value: rest, color: 'var(--muted)' })
  return slices
}

export function Donut({ parts, size = 132 }: { parts: Slice[]; size?: number }) {
  const total = parts.reduce((a, p) => a + p.value, 0) || 1
  let acc = 0
  const stops = parts.map((p) => {
    const start = (acc / total) * 360
    acc += p.value
    const end = (acc / total) * 360
    // A thin gap of the panel colour between slices keeps neighbours apart.
    return `${p.color} ${start}deg ${end - 1.2}deg, var(--panel) ${end - 1.2}deg ${end}deg`
  })
  return (
    <div className="donut" style={{ width: size, height: size, background: `conic-gradient(${stops.join(', ')})` }}>
      <div className="donut-hole">
        <strong>{total}</strong>
        <span>questions</span>
      </div>
    </div>
  )
}

function Figure({ id }: { id: number }) {
  const [url, setUrl] = useState('')
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let active = true
    let objectUrl = ''
    void api.figure(id).then((blob) => {
      if (!active) return
      objectUrl = URL.createObjectURL(blob)
      setUrl(objectUrl)
    }).catch(() => { if (active) setFailed(true) })
    return () => {
      active = false
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [id])
  if (failed) return <span className="muted small">Diagram unavailable</span>
  if (!url) return null
  return (
    <a href={url} target="_blank" rel="noreferrer" title="Open diagram full size">
      <img src={url} alt="Diagram from the question paper" loading="lazy" />
    </a>
  )
}

export function Figures({ ids }: { ids?: number[] }) {
  if (!ids?.length) return null
  return (
    <span className="q-figs">
      {ids.map((id) => <Figure key={id} id={id} />)}
    </span>
  )
}

export function QuestionItem({ q, analysis, showTopic = false }: { q: AnalysisQuestion; analysis: Analysis; showTopic?: boolean }) {
  return (
    <li className="q-item">
      <span className="chip">{paperLabel(analysis, q.paper_id)}</span>
      <span className="q-num">Q{q.number}</span>
      <span className="q-text">
        {q.text}
        <Figures ids={q.figures} />
      </span>
      <span className="q-meta">
        {q.marks != null && <span className="q-marks">{q.marks}m</span>}
        <span className="type-tag">{q.type}</span>
        {showTopic && <span className="muted small">{q.topic}</span>}
      </span>
    </li>
  )
}
