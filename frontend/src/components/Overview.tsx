import type { Analysis, TopicStat } from '../types'
import { Bar, Disclaimer, Donut, Spark, TopicBadges, pct, toSlices } from './common'

export default function Overview({ analysis, subjectId }: { analysis: Analysis; subjectId: number }) {
  const n = analysis.paper_count
  const real = analysis.topics.filter((t) => t.count > 0 && !t.name.startsWith('Other') && !t.name.startsWith('Miscellaneous'))
  const studyFirst = real.slice(0, 8)
  const due = real.filter((t) => t.due)
  const rising = real.filter((t) => t.trend === 'rising')
  const never = analysis.topics.filter((t) => t.count === 0)
  const maxShare = Math.max(...studyFirst.map((t) => t.marks_share), 0.0001)
  const types = toSlices(analysis.types)
  const typeTotal = types.reduce((a, t) => a + t.value, 0) || 1
  const unmatched = analysis.topics.find((t) => t.name.startsWith('Other'))
  const labels = analysis.papers.map((p) => p.label || String(p.year))
  const everyPaper = real.filter((t) => t.papers_appeared === n).length
  const top3Share = real.slice(0, 3).reduce((a, t) => a + t.marks_share, 0)
  const biggestRepeat = analysis.repeats[0]

  return (
    <div className="stack-lg">
      <Disclaimer compact />
      <div className="kpis">
        <Kpi value={real.length} label="Topics found" sub={`across ${n} papers`} />
        <Kpi value={everyPaper} label="Asked every paper" sub="the safest bets" />
        <Kpi value={pct(top3Share)} label="Marks from top 3" sub="of all marks asked" />
        <Kpi
          value={analysis.repeats.length}
          label="Repeated questions"
          sub={biggestRepeat ? `top one asked ${biggestRepeat.times}×` : 'none yet'}
        />
      </div>

      {n < 4 && (
        <div className="alert warn">
          Only {n} paper{n === 1 ? '' : 's'} so far. Patterns get reliable from about 4–5 papers, so add more years if you can.
        </div>
      )}
      {analysis.mode === 'auto' && (
        <div className="alert info">
          Topics were grouped automatically from the questions' wording.{' '}
          <a href={`#/s/${subjectId}/syllabus`}>Add the syllabus</a> for cleaner, named topics.
        </div>
      )}

      <div className="dash-grid">
        <section className="panel span-2">
          <div className="panel-head">
            <div>
              <h2>Study these first</h2>
              <p>Ranked by how many papers ask it, the marks it carries, and how recently it was asked.</p>
            </div>
            <a href={`#/s/${subjectId}/topics`} className="small-link">
              All topics →
            </a>
          </div>
          <ol className="rank">
            {studyFirst.map((t, i) => (
              <li key={t.name}>
                <span className="rank-n">{String(i + 1).padStart(2, '0')}</span>
                <div className="rank-body">
                  <div className="rank-top">
                    <span className="rank-title">{t.name}</span>
                    <TopicBadges topic={t} total={n} />
                  </div>
                  <Bar value={t.marks_share} max={maxShare} />
                  <div className="rank-meta">
                    <span>
                      <b>{t.papers_appeared}</b>/{n} papers
                    </span>
                    <span>
                      <b>{pct(t.marks_share)}</b> of marks
                    </span>
                    <span>
                      <b>{t.count}</b> question{t.count === 1 ? '' : 's'}
                    </span>
                    {t.unit && <span className="unit">{t.unit}</span>}
                  </div>
                </div>
                <Spark values={t.marks_per_paper} labels={labels} />
              </li>
            ))}
          </ol>
        </section>

        <div className="stack">
          <section className="panel">
            <div className="panel-head">
              <div>
                <h2>Rising and due</h2>
                <p>Topics to watch for the next paper.</p>
              </div>
            </div>
            <table className="watch-table">
              <thead>
                <tr>
                  <th>Topic</th>
                  <th className="num">Papers</th>
                  <th className="num">Last asked</th>
                </tr>
              </thead>
              <WatchGroup
                kind="rising"
                title="Rising"
                hint="Asked more often in recent papers"
                topics={rising}
                total={n}
                empty="No clear risers yet."
              />
              <WatchGroup
                kind="due"
                title="Might be due"
                hint="Usually asked, but missing from the latest paper"
                topics={due}
                total={n}
                empty="Nothing stands out. The latest paper covered all the regular topics."
              />
            </table>
          </section>

          <section className="panel">
            <div className="panel-head">
              <h2>Kinds of questions</h2>
            </div>
            <div className="donut-wrap">
              <Donut parts={types} />
              <ul className="legend">
                {types.map((t) => (
                  <li key={t.label}>
                    <span className="swatch" style={{ background: t.color }} />
                    <span className="legend-label">{t.label}</span>
                    <span className="legend-value">{pct(t.value / typeTotal)}</span>
                  </li>
                ))}
              </ul>
            </div>
          </section>
        </div>
      </div>

      <div className="dash-grid">
        {analysis.units.length > 0 && (
          <section className="panel span-2">
            <div className="panel-head">
              <div>
                <h2>Marks by unit</h2>
                <p>Where the marks have come from across all papers.</p>
              </div>
            </div>
            <div className="units">
              {analysis.units.map((u) => (
                <div key={u.name} className="unit-row">
                  <span className="unit-name">{u.name}</span>
                  <Bar value={u.marks_share} max={analysis.units[0].marks_share} />
                  <span className="unit-value">{pct(u.marks_share)}</span>
                </div>
              ))}
            </div>
          </section>
        )}
        {never.length > 0 && (
          <section className="panel">
            <div className="panel-head">
              <div>
                <h2>Might come up in future</h2>
                <p>In your syllabus but not asked in any uploaded paper yet. Examiners do pick these, so don't skip them.</p>
              </div>
            </div>
            <div className="chips">
              {never.map((t) => (
                <span key={t.name} className="chip">
                  {t.name}
                </span>
              ))}
            </div>
          </section>
        )}
      </div>

      {unmatched && unmatched.count > 0 && (
        <p className="muted small">
          {unmatched.count} question{unmatched.count === 1 ? '' : 's'} didn't match any syllabus topic. Adding keywords to your
          syllabus topics helps.
        </p>
      )}
    </div>
  )
}

/** One labelled block of rows in the "Rising and due" table. */
function WatchGroup({
  kind,
  title,
  hint,
  topics,
  total,
  empty,
}: {
  kind: 'rising' | 'due'
  title: string
  hint: string
  topics: TopicStat[]
  total: number
  empty: string
}) {
  return (
    <tbody className={`watch-group ${kind}`}>
      <tr className="watch-head">
        <th colSpan={3} scope="rowgroup">
          <span className={`badge ${kind}`}>
            {kind === 'rising' ? '▲' : '●'} {title}
          </span>
          <span className="watch-hint">{hint}</span>
        </th>
      </tr>
      {topics.length ? (
        topics.map((t) => (
          <tr key={t.name}>
            <td className="watch-topic">{t.name}</td>
            <td className="num">
              {t.papers_appeared}/{total}
            </td>
            <td className="num">{t.last_seen_label ?? '–'}</td>
          </tr>
        ))
      ) : (
        <tr>
          <td colSpan={3} className="muted small">
            {empty}
          </td>
        </tr>
      )}
    </tbody>
  )
}

function Kpi({ value, label, sub }: { value: number | string; label: string; sub: string }) {
  return (
    <div className="kpi">
      <span className="kpi-label">{label}</span>
      <strong className="kpi-value">{value}</strong>
      <span className="kpi-sub">{sub}</span>
    </div>
  )
}
