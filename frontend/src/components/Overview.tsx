import type { Analysis } from '../types'
import { Bar, TopicBadges, pct } from './common'

export default function Overview({ analysis, subjectId }: { analysis: Analysis; subjectId: number }) {
  const n = analysis.paper_count
  const real = analysis.topics.filter((t) => t.count > 0 && !t.name.startsWith('Other') && !t.name.startsWith('Miscellaneous'))
  const studyFirst = real.slice(0, 8)
  const due = real.filter((t) => t.due)
  const rising = real.filter((t) => t.trend === 'rising')
  const never = analysis.topics.filter((t) => t.count === 0)
  const years = analysis.papers.map((p) => p.year)
  const maxShare = Math.max(...studyFirst.map((t) => t.marks_share), 0.0001)
  const typeTotal = Object.values(analysis.types).reduce((a, b) => a + b, 0)
  const unmatched = analysis.topics.find((t) => t.name.startsWith('Other'))

  return (
    <div className="stack">
      <div className="stats">
        <Stat value={n} label="papers analysed" />
        <Stat value={years.length ? `${Math.min(...years)}–${Math.max(...years)}` : '–'} label="years covered" />
        <Stat value={analysis.question_count} label="questions read" />
        <Stat value={analysis.repeats.length} label="repeated questions" />
      </div>

      {n < 3 && (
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

      <section className="card">
        <div className="section-head">
          <div>
            <h2>Study these first</h2>
            <p className="muted small">Ranked by how many papers ask it, the marks it carries, and how recently it was asked.</p>
          </div>
          <a href={`#/s/${subjectId}/topics`} className="small">
            All topics →
          </a>
        </div>
        <ol className="rank">
          {studyFirst.map((t, i) => (
            <li key={t.name}>
              <span className="rank-n">{String(i + 1).padStart(2, '0')}</span>
              <div className="rank-body">
                <div className="row space-between wrap gap">
                  <span className="rank-title">{t.name}</span>
                  <TopicBadges topic={t} total={n} />
                </div>
                <Bar value={t.marks_share} max={maxShare} />
                <div className="muted small">
                  In {t.papers_appeared} of {n} papers · {t.count} question{t.count === 1 ? '' : 's'} · {pct(t.marks_share)} of
                  marks{t.unit ? ` · ${t.unit}` : ''}
                </div>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <div className="two-col">
        <section className="card">
          <div className="section-head">
            <div>
              <h2>Likely due this time</h2>
              <p className="muted small">Asked in most papers, but missing from the latest one.</p>
            </div>
          </div>
          {due.length ? (
            <ul className="plain">
              {due.map((t) => (
                <li key={t.name}>
                  <strong>{t.name}</strong>
                  <span className="muted small">
                    {t.papers_appeared}/{n} papers · last {t.last_seen_label}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">Nothing stands out. The latest paper covered all the regular topics.</p>
          )}
        </section>

        <section className="card">
          <div className="section-head">
            <div>
              <h2>Rising topics</h2>
              <p className="muted small">Showing up more in recent papers than older ones.</p>
            </div>
          </div>
          {rising.length ? (
            <ul className="plain">
              {rising.map((t) => (
                <li key={t.name}>
                  <strong>{t.name}</strong>
                  <span className="muted small">{t.papers_appeared}/{n} papers</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">No clear risers yet.</p>
          )}
        </section>
      </div>

      <div className="two-col">
        {analysis.units.length > 0 && (
          <section className="card">
            <div className="section-head">
              <h2>Marks by unit</h2>
            </div>
            {analysis.units.map((u) => (
              <div key={u.name} className="unit-row">
                <div className="row space-between">
                  <span>{u.name}</span>
                  <span className="figure">{pct(u.marks_share)}</span>
                </div>
                <Bar value={u.marks_share} max={analysis.units[0].marks_share} />
              </div>
            ))}
          </section>
        )}
        <section className="card">
          <div className="section-head">
            <h2>Kinds of questions</h2>
          </div>
          {Object.entries(analysis.types).map(([type, count]) => (
            <div key={type} className="unit-row">
              <div className="row space-between">
                <span>{type}</span>
                <span className="figure">
                  {pct(count / typeTotal)} <span className="muted small">({count})</span>
                </span>
              </div>
              <Bar value={count} max={Math.max(...Object.values(analysis.types))} />
            </div>
          ))}
        </section>
      </div>

      {never.length > 0 && (
        <section className="card">
          <div className="section-head">
            <div>
              <h2>Never asked so far</h2>
              <p className="muted small">In your syllabus but not in any uploaded paper. Low priority, not zero.</p>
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

      {unmatched && unmatched.count > 0 && (
        <p className="muted small">
          {unmatched.count} question{unmatched.count === 1 ? '' : 's'} didn't match any syllabus topic. Adding keywords to your
          syllabus topics helps (see the Syllabus tab).
        </p>
      )}
    </div>
  )
}

function Stat({ value, label }: { value: number | string; label: string }) {
  return (
    <div className="stat">
      <div className="stat-value">{value}</div>
      <div className="eyebrow">{label}</div>
    </div>
  )
}
