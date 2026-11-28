import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import { hasUnsaved, useAllBatches } from './batchStore'
import Icon, { Logo } from './components/Icon'
import Sidebar from './components/Sidebar'
import Home from './pages/Home'
import SubjectPage from './pages/SubjectPage'
import type { Subject } from './types'

export const SECTIONS = [
  { id: 'overview', label: 'Overview', icon: 'overview' },
  { id: 'topics', label: 'Topics', icon: 'topics' },
  { id: 'repeats', label: 'Repeated questions', icon: 'repeats' },
  { id: 'papers', label: 'Papers', icon: 'papers' },
  { id: 'syllabus', label: 'Syllabus', icon: 'syllabus' },
] as const

interface Route {
  subjectId: number | null
  section: string
  create: boolean
}

// Tiny hash router: "#/" home, "#/new" home with the create form open,
// "#/s/3/topics" subject 3's Topics section.
function parseHash(): Route {
  const parts = window.location.hash.replace(/^#\/?/, '').split('/')
  if (parts[0] === 's' && /^\d+$/.test(parts[1] ?? '')) {
    const section = SECTIONS.some((s) => s.id === parts[2]) ? parts[2] : 'overview'
    return { subjectId: Number(parts[1]), section, create: false }
  }
  return { subjectId: null, section: '', create: parts[0] === 'new' }
}

export function navigate(path: string) {
  window.location.hash = path
}

export type AccountControls = {
  name: string
  email?: string
  signOut: () => Promise<void>
  pending: boolean
  error: string
}

export default function App({ account }: { account?: AccountControls }) {
  const [route, setRoute] = useState(parseHash)
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [error, setError] = useState('')
  const [menuOpen, setMenuOpen] = useState(false)

  const refreshSubjects = useCallback(async () => {
    try {
      setSubjects(await api.subjects())
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }, [])

  useEffect(() => {
    refreshSubjects()
  }, [refreshSubjects])

  // Unsaved photo batches only live in this tab: warn before it is closed or reloaded.
  const batches = useAllBatches()
  const unsaved = batches.some(hasUnsaved)
  useEffect(() => {
    if (!unsaved) return
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault()
      e.returnValue = ''
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [unsaved])

  useEffect(() => {
    const onChange = () => {
      setRoute(parseHash())
      setMenuOpen(false)
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return (
    <div className={menuOpen ? 'shell menu-open' : 'shell'}>
      <header className="mobile-bar">
        <a className="brand" href="#/">
          <Logo size={24} />
          <span>PYQ Lens</span>
        </a>
        <button className="icon-btn" onClick={() => setMenuOpen((x) => !x)} aria-label="Menu" aria-expanded={menuOpen}>
          <Icon name={menuOpen ? 'close' : 'menu'} />
        </button>
      </header>

      <Sidebar
        subjects={subjects}
        activeId={route.subjectId}
        section={route.section}
        account={
          account && {
            ...account,
            // Unsaved photos only live in this tab: confirm before signing out.
            signOut: async () => {
              if (!unsaved || window.confirm('Sign out and discard your unsaved photo batches?')) await account.signOut()
            },
          }
        }
      />
      <div className="scrim" onClick={() => setMenuOpen(false)} />

      <main className="main">
        <div className="main-inner">
          {account?.error && (
            <div className="alert error" role="alert">
              {account.error}
            </div>
          )}
          {error && <div className="alert error">{error}</div>}
          {route.subjectId === null ? (
            <Home key={String(route.create)} subjects={subjects} startCreating={route.create} onCreated={refreshSubjects} />
          ) : (
            <SubjectPage
              key={route.subjectId}
              subjectId={route.subjectId}
              section={route.section}
              onSubjectsChanged={refreshSubjects}
            />
          )}
        </div>
        <footer className="footer">
          Patterns from past papers are a guide, not a guarantee. PYQ Lens can miss topics; prepare the whole syllabus first.
        </footer>
      </main>
    </div>
  )
}
