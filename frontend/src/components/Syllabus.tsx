import { useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { api } from '../api'
import { cleanPaste, looksRunTogether, repairSyllabus } from '../syllabusFix'
import type { Subject } from '../types'

const EXAMPLE = `Unit 2: Process Management
CPU scheduling: FCFS, SJF, round robin, waiting time, gantt chart
Processes and threads: process states, PCB, context switch
Unit 3: Deadlocks
Deadlocks: banker's algorithm, safe state, deadlock avoidance`

// For people who'd rather not type the syllabus: give an AI chat the course
// PDFs / slides with this prompt and paste back what it writes.
//
// Every line is a "- " list item on purpose: chat apps (NotebookLM included)
// show plain lines as one paragraph, and copying that gives one long line.
// List items stay on separate lines; parse_syllabus drops the leading "- ".
const AI_PROMPT = `I'm attaching my course syllabus and lecture notes (PDFs / slides). Turn them into a syllabus in exactly this format:

- Unit 1: <unit name>
- <Topic>: <keyword>, <keyword>, <keyword>
- <Topic>: <keyword>, <keyword>
- Unit 2: <unit name>
- <Topic>: <keyword>, <keyword>, <keyword>

Rules:
- Write it as a list: every unit line and every topic line starts with "- " and is a separate list item on its own line. Never join lines into a paragraph.
- One topic per line, under the unit it belongs to.
- After the colon, list 3 to 8 keywords: the subtopics, algorithms, terms and formulas an exam question on that topic would mention.
- Use the exact words the material uses (for example "banker's algorithm", not "a deadlock avoidance method").
- No numbering, sub-bullets, bold text, headings or explanations.
- Reply with only the list, nothing before or after it.

Example:
${EXAMPLE.split('\n')
  .map((line) => `- ${line}`)
  .join('\n')}`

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
  const [copied, setCopied] = useState<'' | 'done' | 'select'>('')
  const [showPrompt, setShowPrompt] = useState(false)
  const promptRef = useRef<HTMLPreElement>(null)
  const dirty = text !== subject.syllabus
  const runTogether = looksRunTogether(text)
  // Set when a paste (or the button) split run-together text into lines.
  const [splitNote, setSplitNote] = useState('')

  function splitIntoLines(value: string): string {
    const fixed = repairSyllabus(value)
    const lines = fixed.split('\n').filter((l) => l.trim()).length
    setSplitNote(
      `The syllabus arrived as one long line, so it was split into ${lines} lines (units and topics). ` +
        'Check that each topic starts in the right place, then save.',
    )
    return fixed
  }

  // AI chat apps copy their answer with the line breaks removed: put them back
  // on paste, so what lands in the box is already one topic per line.
  function onPaste(e: React.ClipboardEvent<HTMLTextAreaElement>) {
    const pasted = cleanPaste(e.clipboardData.getData('text/plain'))
    if (!looksRunTogether(pasted)) return
    e.preventDefault()
    const box = e.currentTarget
    const fixed = splitIntoLines(pasted)
    setText(text.slice(0, box.selectionStart) + fixed + text.slice(box.selectionEnd))
  }

  async function copyPrompt() {
    try {
      await navigator.clipboard.writeText(AI_PROMPT)
      setCopied('done')
    } catch {
      // No clipboard access (blocked, or not https): show the prompt and
      // select it, so Ctrl+C / Cmd+C copies it.
      flushSync(() => setShowPrompt(true))
      const range = document.createRange()
      if (promptRef.current) range.selectNodeContents(promptRef.current)
      window.getSelection()?.removeAllRanges()
      window.getSelection()?.addRange(range)
      setCopied('select')
    }
    setTimeout(() => setCopied(''), 4000)
  }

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
    <div className="stack">
      <section className="card ai-syllabus">
        <div className="ai-syllabus-head">
          <div>
            <h3>Too lazy to write it? Let an AI do it</h3>
            <p className="muted small">
              Attach your syllabus PDF and lecture slides (PDFs or PPTs) to{' '}
              <a href="https://chatgpt.com/" target="_blank" rel="noreferrer">
                ChatGPT
              </a>{' '}
              if you have 10 files or fewer, or to another AI chat you use, and send this prompt with them. Too many files for
              those? Use{' '}
              <a href="https://notebooklm.google.com/" target="_blank" rel="noreferrer">
                NotebookLM
              </a>{' '}
              (free, from Google; it takes up to 50 files): create a notebook, add the files, and send the prompt in its chat.
              Paste the reply into the box below, check it, and save.
            </p>
          </div>
          <div className="ai-syllabus-actions">
            <button className="btn primary small" onClick={() => void copyPrompt()}>
              {copied === 'done' ? 'Copied ✓' : copied === 'select' ? 'Selected: press Ctrl+C' : 'Copy prompt'}
            </button>
            <button className="link" onClick={() => setShowPrompt((x) => !x)} aria-expanded={showPrompt}>
              {showPrompt ? 'Hide the prompt' : 'Show the prompt'}
            </button>
          </div>
        </div>
        {showPrompt && (
          <pre className="ai-prompt" ref={promptRef}>
            {AI_PROMPT}
          </pre>
        )}
        <p className="muted small ai-syllabus-note">
          <strong>Writing it yourself is still better.</strong> You know which words your papers actually use, and an AI can
          miss topics or invent ones that aren't in your course. Read its answer before saving.
        </p>
      </section>

      <div className="two-col wide-left">
        <section className="card stack">
          <div>
            <h2>Syllabus topics</h2>
            <p className="muted small">
              {mode === 'syllabus'
                ? 'Each question is matched to the closest topic below.'
                : 'No syllabus yet, so topics are being guessed from the questions. Paste the syllabus to get named topics.'}
            </p>
            <p className="muted small">
              Write down the units, topics and subtopics in the format shown in the box (see "How to write it"), or use the AI
              prompt above.
            </p>
          </div>
          <textarea
            className="mono"
            rows={18}
            value={text}
            onChange={(e) => {
              setText(e.target.value)
              setSplitNote('')
            }}
            onPaste={onPaste}
            placeholder={EXAMPLE}
            aria-label="Syllabus"
          />
          {runTogether ? (
            <div className="alert warn split-alert" role="alert">
              <span>
                <strong>Several topics are on one line.</strong> Each unit and each topic needs its own line, or they are read
                as one big topic.
              </span>
              <button className="btn small" type="button" onClick={() => setText(splitIntoLines(text))}>
                Split into lines
              </button>
            </div>
          ) : (
            splitNote && (
              <div className="alert info" role="status">
                {splitNote}
              </div>
            )
          )}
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
    </div>
  )
}
