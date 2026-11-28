import { useState } from 'react'
import { SECTIONS, type AccountControls } from '../App'
import { hasUnsaved, useAllBatches } from '../batchStore'
import type { Subject } from '../types'
import Icon, { Logo } from './Icon'

export default function Sidebar({
  subjects,
  activeId,
  section,
  account,
}: {
  subjects: Subject[] | null
  activeId: number | null
  section: string
  account?: AccountControls
}) {
  const [query, setQuery] = useState('')
  const batches = useAllBatches()
  const q = query.trim().toLowerCase()
  const list = (subjects ?? []).filter((s) => !q || `${s.name} ${s.code}`.toLowerCase().includes(q))

  return (
    <aside className="sidebar">
      <a className="brand" href="#/">
        <Logo />
        <span>PYQ Lens</span>
      </a>

      <nav className="side-nav">
        <a className={activeId === null ? 'side-link active' : 'side-link'} href="#/">
          <Icon name="home" />
          Home
        </a>
      </nav>

      <div className="side-label">
        <span>Subjects</span>
        <a href="#/new" className="side-add" aria-label="New subject" title="New subject">
          <Icon name="plus" size={16} />
        </a>
      </div>

      {(subjects?.length ?? 0) > 5 && (
        <label className="side-search">
          <Icon name="search" size={15} />
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Find subject" aria-label="Find subject" />
        </label>
      )}

      <div className="side-subjects">
        {subjects === null && <p className="side-empty">Loading…</p>}
        {subjects?.length === 0 && <p className="side-empty">No subjects yet.</p>}
        {list.map((s) => {
          const active = s.id === activeId
          return (
            <div key={s.id} className={active ? 'side-subject active' : 'side-subject'}>
              <a className="side-subject-name" href={`#/s/${s.id}`}>
                <span className="dot-mark" />
                <span className="truncate">{s.name}</span>
                {hasUnsaved(batches.find((b) => b.subjectId === s.id)) && (
                  <span
                    className="side-pending"
                    title={
                      batches.find((b) => b.subjectId === s.id)?.phase === 'reading'
                        ? 'Reading photos…'
                        : 'Photos waiting to be checked and saved'
                    }
                  />
                )}
                <span className="side-count">{s.paper_count}</span>
              </a>
              {active && (
                <nav className="side-sections">
                  {SECTIONS.map((sec) => (
                    <a
                      key={sec.id}
                      href={`#/s/${s.id}/${sec.id}`}
                      className={section === sec.id ? 'side-link sub active' : 'side-link sub'}
                    >
                      <Icon name={sec.icon} size={16} />
                      {sec.label}
                    </a>
                  ))}
                </nav>
              )}
            </div>
          )
        })}
      </div>

      {account ? (
        <div className="side-account">
          <span className="avatar" aria-hidden="true">
            {initials(account.name || account.email || '?')}
          </span>
          <span className="side-account-who">
            <strong className="truncate">{account.name || 'Your account'}</strong>
            {account.email && <span className="truncate">{account.email}</span>}
          </span>
          <button
            type="button"
            className="icon-btn"
            disabled={account.pending}
            onClick={() => void account.signOut()}
            aria-label="Sign out"
            title="Sign out"
          >
            <Icon name="logout" size={16} />
          </button>
        </div>
      ) : (
        <div className="side-foot">
          <span>Free &amp; open source</span>
          <a href="https://github.com/ManishAdithya/pyq-lens" target="_blank" rel="noreferrer">
            GitHub
          </a>
        </div>
      )}
    </aside>
  )
}

function initials(name: string): string {
  const parts = name.trim().split(/[\s@._-]+/).filter(Boolean)
  return ((parts[0]?.[0] ?? '?') + (parts[1]?.[0] ?? '')).toUpperCase()
}
