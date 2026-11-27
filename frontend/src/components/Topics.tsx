import { Fragment, useMemo, useState } from 'react'
import type { Analysis, TopicStat } from '../types'
import { QuestionItem, TopicBadges, pct } from './common'

type SortKey = 'priority' | 'count' | 'marks_share' | 'papers_appeared' | 'name'

const COLUMNS: { key: SortKey; label: string }[] = [
  { key: 'name', label: 'Topic' },
  { key: 'papers_appeared', label: 'Papers' },
  { key: 'count', label: 'Questions' },
  { key: 'marks_share', label: 'Marks' },
  { key: 'priority', label: 'Priority' },
]

export default function Topics({ analysis }: { analysis: Analysis }) {
  const [sort, setSort] = useState<SortKey>('priority')
  const [open, setOpen] = useState<string | null>(null)
  const [view, setView] = useState<'table' | 'heatmap'>('table')
  const n = analysis.paper_count

  const topics = useMemo(() => {
    const list = [...analysis.topics]
    list.sort((a, b) => {
      if (sort === 'name') return a.name.localeCompare(b.name)
      return (b[sort] as number) - (a[sort] as number)
    })
    return list
  }, [analysis.topics, sort])

  const byId = useMemo(() => new Map(analysis.questions.map((q) => [q.id, q])), [analysis.questions])

  return (
    <div className="stack">
      <div className="row space-between wrap gap">
        <p className="muted small">Click a topic to see every question asked on it.</p>
        <div className="segmented" role="group" aria-label="View">
          <button className={view === 'table' ? 'on' : ''} onClick={() => setView('table')}>
            Table
          </button>
          <button className={view === 'heatmap' ? 'on' : ''} onClick={() => setView('heatmap')}>
            Year by year
          </button>
        </div>
      </div>

      {view === 'table' ? (
        <div className="card table-wrap">
          <table className="table">
            <thead>
              <tr>
                {COLUMNS.map((c) => (
                  <th key={c.key}>
                    <button className={sort === c.key ? 'th-btn on' : 'th-btn'} onClick={() => setSort(c.key)}>
                      {c.label}
                      {sort === c.key ? ' ▾' : ''}
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {topics.map((t) => (
                <Fragment key={t.name}>
                  <tr className={open === t.name ? 'open clickable' : 'clickable'} onClick={() => setOpen(open === t.name ? null : t.name)}>
                    <td>
                      <div className="topic-cell">
                        <strong>{t.name}</strong>
                        {t.unit && <span className="muted small">{t.unit}</span>}
                        <TopicBadges topic={t} total={n} />
                      </div>
                    </td>
                    <td className="num">
                      {t.papers_appeared}/{n}
                    </td>
                    <td className="num">{t.count}</td>
                    <td className="num">{pct(t.marks_share)}</td>
                    <td>
                      <PriorityDots topic={t} />
                    </td>
                  </tr>
                  {open === t.name && (
                    <tr className="detail">
                      <td colSpan={5}>
                        {t.count === 0 ? (
                          <p className="muted">Not asked in any uploaded paper.</p>
                        ) : (
                          <>
                            <p className="muted small">
                              Question styles:{' '}
                              {Object.entries(t.types)
                                .map(([k, v]) => `${k} ${v}`)
                                .join(' · ')}
                              {t.last_seen_label && ` · last asked ${t.last_seen_label}`}
                            </p>
                            <ul className="q-list">
                              {t.question_ids.map((id) => {
                                const q = byId.get(id)
                                return q ? <QuestionItem key={id} q={q} analysis={analysis} /> : null
                              })}
                            </ul>
                          </>
                        )}
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Heatmap analysis={analysis} topics={topics} />
      )}
    </div>
  )
}

function PriorityDots({ topic }: { topic: TopicStat }) {
  const level = topic.count === 0 ? 0 : Math.max(1, Math.round(topic.priority * 5))
  return (
    <span className="dots" title={`Priority ${Math.round(topic.priority * 100)} / 100`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} className={i <= level ? 'dot on' : 'dot'} />
      ))}
    </span>
  )
}

function Heatmap({ analysis, topics }: { analysis: Analysis; topics: TopicStat[] }) {
  const max = Math.max(1, ...topics.flatMap((t) => t.marks_per_paper))
  return (
    <div className="card table-wrap">
      <p className="muted small">Marks asked from each topic in each paper. A stronger shade means more marks.</p>
      <table className="heatmap">
        <thead>
          <tr>
            <th />
            {analysis.papers.map((p) => (
              <th key={p.id} className="hm-col">
                {p.label || p.year}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {topics.map((t) => (
            <tr key={t.name}>
              <th className="hm-row">{t.name}</th>
              {t.marks_per_paper.map((m, i) => (
                <td
                  key={i}
                  className={m / max > 0.5 ? 'hm-cell strong' : 'hm-cell'}
                  style={{ ['--v' as string]: m / max }}
                  title={`${t.name}, ${analysis.papers[i].label}: ${t.per_paper[i]} question(s), ${m} marks`}
                >
                  {m > 0 ? m : ''}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
