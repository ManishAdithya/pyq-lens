import { useState } from 'react'
import { api } from '../api'
import type { Subject } from '../types'

const EXAMPLE = `Unit 2: Process Management
CPU scheduling: FCFS, SJF, round robin, waiting time, gantt chart
Processes and threads: process states, PCB, context switch
Unit 3: Deadlocks
Deadlocks: banker's algorithm, safe state, deadlock avoidance`

export default function Syllabus({
  subject,
  mode,
  onSaved,
}: {
  subject: Subject
  mode: 'syllabus' | 'auto'
  onSaved: () => Promise<void>
}) {
  const [text, setText] = useState(subject.syllabus)
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null)
  const dirty = text !== subject.syllabus

  async function save() {
    setSaving(true)
    setMsg(null)
    try {
      await api.updateSubject(subject.id, { syllabus: text })
      await onSaved()
      setMsg({ kind: 'ok', text: text.trim() ? 'Saved. Topics are now grouped by your syllabus.' : 'Cleared. Topics will be found automatically.' })
    } catch (e) {
      setMsg({ kind: 'error', text: (e as Error).message })
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="two-col wide-left">
      <section className="card stack">
        <div>
          <h2>Syllabus topics</h2>
          <p className="muted small">
            {mode === 'syllabus'
              ? 'Each question is matched to the closest topic below.'
              : 'No syllabus yet, so topics are being guessed from the questions. Paste the syllabus to get named topics.'}
          </p>
        </div>
        <textarea
          className="mono"
          rows={18}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={EXAMPLE}
          aria-label="Syllabus"
        />
        <div className="row gap">
          <button className="btn primary" onClick={save} disabled={!dirty || saving}>
            {saving ? 'Saving…' : 'Save syllabus'}
          </button>
          {dirty && (
            <button className="btn" onClick={() => setText(subject.syllabus)} disabled={saving}>
              Undo changes
            </button>
          )}
        </div>
        {msg && <div className={`alert ${msg.kind === 'ok' ? 'success' : 'error'}`}>{msg.text}</div>}
      </section>

      <aside className="card stack help">
        <h3>How to write it</h3>
        <ul>
          <li>One topic per line.</li>
          <li>
            Add keywords after a colon: <code>Deadlocks: banker's algorithm, safe state</code>. Keywords are the biggest boost to
            accuracy. Use the words your papers actually use.
          </li>
          <li>
            Lines starting with <code>Unit 1:</code>, <code>Module 2</code> or <code>#</code> group the topics under them, and
            you get a marks-by-unit chart.
          </li>
          <li>Copying the syllabus from your university's PDF and splitting it into lines works well.</li>
        </ul>
        <button className="btn small" onClick={() => setText(EXAMPLE)}>
          Insert example
        </button>
      </aside>
    </div>
  )
}
