import { useEffect, useState } from 'react'
import Home from './pages/Home'
import SubjectPage from './pages/SubjectPage'

// Tiny hash router: "#/" is home, "#/s/3/topics" is subject 3's Topics tab.
function parseHash(): { subjectId: number | null; tab: string } {
  const parts = window.location.hash.replace(/^#\/?/, '').split('/')
  if (parts[0] === 's' && /^\d+$/.test(parts[1] ?? '')) {
    return { subjectId: Number(parts[1]), tab: parts[2] || 'overview' }
  }
  return { subjectId: null, tab: '' }
}

export function navigate(path: string) {
  window.location.hash = path
}

export default function App() {
  const [route, setRoute] = useState(parseHash)

  useEffect(() => {
    const onChange = () => {
      setRoute(parseHash())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return (
    <div className="app">
      <header className="topbar">
        <a className="brand" href="#/">
          <svg viewBox="0 0 32 32" width="24" height="24" aria-hidden="true">
            <rect width="32" height="32" rx="5" fill="var(--ink)" />
            <circle cx="14" cy="14" r="6.5" fill="none" stroke="#fff" strokeWidth="3" />
            <path d="M19 19l6 6" stroke="#fff" strokeWidth="3" strokeLinecap="square" />
          </svg>
          PYQ Lens
        </a>
        <span className="tagline">Past paper analysis</span>
      </header>
      <main className="container">
        {route.subjectId === null ? (
          <Home />
        ) : (
          <SubjectPage key={route.subjectId} subjectId={route.subjectId} tab={route.tab} />
        )}
      </main>
      <footer className="footer">
        <span>PYQ Lens</span>
        <span>Patterns from past papers are a guide, not a guarantee. Cover the whole syllabus.</span>
      </footer>
    </div>
  )
}
