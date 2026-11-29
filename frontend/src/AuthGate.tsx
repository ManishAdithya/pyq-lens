import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { createAuthClient } from '@neon/auth'
import { BetterAuthReactAdapter } from '@neon/auth/react/adapters'
import { api, photosAllowed, setOcrHelper, setPhotosAllowed, setTokenProvider } from './api'
import App from './App'
import { closeAllBatches } from './batchStore'
import HostedNotice, { acceptNotice, noticeAccepted } from './components/HostedNotice'
import { Logo } from './components/Icon'
import InstallApp from './components/InstallApp'
import ServerToast from './components/ServerToast'

/** Seconds-since-epoch expiry from a JWT, or 0 if it can't be read. */
function tokenExpiry(token: string): number {
  try {
    const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
    return typeof payload.exp === 'number' ? payload.exp : 0
  } catch {
    return 0
  }
}

// Asking Neon Auth for the session before every API call adds a network
// round trip to each click. Reuse the token until a minute before it expires
// (and share one in-flight request when several calls start together).
let cached: { token: string; exp: number } | null = null
let inflight: Promise<string | undefined> | null = null

/** Forget the cached token: on sign-out and whenever the account changes. */
function forgetToken() {
  cached = null
  inflight = null
}

function createClient(url: string) {
  const client = createAuthClient(url, { adapter: BetterAuthReactAdapter() })
  setTokenProvider(async () => {
    const now = Date.now() / 1000
    if (cached && cached.exp - 60 > now) return cached.token
    if (!inflight) {
      inflight = client
        .getSession()
        .then((res) => {
          const token = res.data?.session.token
          cached = token ? { token, exp: tokenExpiry(token) } : null
          return token
        })
        .finally(() => {
          inflight = null
        })
    }
    return inflight
  })
  return client
}

type AuthClient = ReturnType<typeof createClient>

const PATTERNS = { title: 'Patterns that matter', text: 'Top topics by marks, rising and fading topics, and questions repeated word for word.' }

/** What the sign-in screen promises: the shared website reads PDFs only. */
function features() {
  return photosAllowed()
    ? [
        { title: 'Photos or PDFs', text: 'Drop a pile of WhatsApp photos. They are read, turned upright and sorted into papers for you.' },
        PATTERNS,
        { title: 'Diagrams kept', text: 'State diagrams, circuits and tables stay with their questions.' },
      ]
    : [
        { title: 'Upload PDFs', text: 'Add a few years of question papers as PDFs. Every question is read and grouped by topic.' },
        PATTERNS,
        { title: 'Check and correct', text: 'Open any paper to fix how it was split into questions; the analysis updates straight away.' },
      ]
}

/** Full-screen layout shared by the sign-in form and the loading states. */
function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="auth-shell">
      <section className="auth-aside" aria-hidden="false">
        <div className="auth-glow" aria-hidden="true" />
        <div className="brand auth-brand">
          <Logo size={30} />
          <span>PYQ Lens</span>
        </div>
        <div className="auth-pitch">
          <span className="kicker">Previous year question analysis</span>
          <h2>
            See what your exam <span className="grad-text">keeps asking.</span>
          </h2>
          <ul className="auth-features">
            {features().map((f) => (
              <li key={f.title}>
                <span className="auth-check" aria-hidden="true">
                  ✓
                </span>
                <div>
                  <strong>{f.title}</strong>
                  <span>{f.text}</span>
                </div>
              </li>
            ))}
          </ul>
        </div>
        <p className="auth-note">
          Patterns from past papers are a guide, not a guarantee. Prepare the whole syllabus first.
        </p>
      </section>
      <section className="auth-main">{children}</section>
    </main>
  )
}

function Waiting({ text }: { text: string }) {
  return (
    <AuthLayout>
      <div className="auth-card auth-waiting" role="status">
        <span className="spinner" aria-hidden="true" />
        <p>{text}</p>
      </div>
    </AuthLayout>
  )
}

/** What the server says about this copy of PYQ Lens. */
type Site = { notice: boolean }

function Account({ client, site }: { client: AuthClient; site: Site }) {
  const { data, isPending, error: sessionError } = client.useSession()
  const user = data?.user
  const previousUser = useRef<string | undefined>(undefined)
  const [creating, setCreating] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  // The shared site's limits must be accepted (once per browser) before use.
  const [accepted, setAccepted] = useState(() => !site.notice || noticeAccepted())
  const [agreed, setAgreed] = useState(false)
  const mustAgree = creating && !accepted

  function accept() {
    acceptNotice()
    setAccepted(true)
  }

  useEffect(() => {
    if (isPending) return
    if (previousUser.current !== user?.id) forgetToken()
    if (previousUser.current && previousUser.current !== user?.id) closeAllBatches()
    previousUser.current = user?.id
  }, [isPending, user?.id])

  function switchMode(next: boolean) {
    if (pending || next === creating) return
    setCreating(next)
    setError('')
    setMessage('')
    setShowPassword(false)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const email = String(fields.get('email')).trim()
    const password = String(fields.get('password'))
    if (mustAgree) {
      if (!agreed) return
      accept()
    }
    setPending(true)
    setError('')
    setMessage('')
    try {
      const result = creating
        ? await client.signUp.email({ name: String(fields.get('name')).trim(), email, password })
        : await client.signIn.email({ email, password })
      if (result.error) throw new Error(result.error.message || 'Account request failed.')
      if (creating && !(await client.getSession()).data?.user) {
        setCreating(false)
        setMessage('Account created. Check your email for the verification link, then sign in.')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Account request failed.')
    } finally {
      setPending(false)
    }
  }

  async function signOut() {
    setPending(true)
    setError('')
    try {
      const result = await client.signOut()
      if (result.error) throw new Error(result.error.message || 'Sign-out failed.')
      forgetToken()
      closeAllBatches()
      window.location.hash = '#/'
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-out failed.')
    } finally {
      setPending(false)
    }
  }

  if (user && !accepted) {
    return (
      <AuthLayout>
        <div className="auth-card">
          <div className="brand auth-brand-mobile">
            <Logo size={26} />
            <span>PYQ Lens</span>
          </div>
          <div className="auth-heading">
            <h1>One thing first</h1>
            <p>Please read this before you continue.</p>
          </div>
          <HostedNotice checked={agreed} onChange={setAgreed} />
          <button className="btn primary lg auth-submit" type="button" disabled={!agreed} onClick={accept}>
            Accept and continue
          </button>
          <p className="auth-switch">
            Signed in as {user.email}.{' '}
            <button type="button" className="link" disabled={pending} onClick={() => void signOut()}>
              Sign out
            </button>
          </p>
        </div>
      </AuthLayout>
    )
  }
  if (user) {
    return <App key={user.id} account={{ name: user.name, email: user.email, signOut, pending, error }} />
  }
  if (isPending) return <Waiting text="Checking your session…" />

  return (
    <AuthLayout>
      <div className="auth-card">
        <div className="brand auth-brand-mobile">
          <Logo size={26} />
          <span>PYQ Lens</span>
        </div>
        {!creating && (
          <button type="button" className="auth-new-banner" disabled={pending} onClick={() => switchMode(true)}>
            <span>
              New to PYQ Lens? <strong>Sign up first</strong>
            </span>
            <span aria-hidden="true">→</span>
          </button>
        )}
        <div className="auth-tabs" role="tablist" aria-label="Account">
          <button
            type="button"
            role="tab"
            aria-selected={!creating}
            className={!creating ? 'on' : ''}
            onClick={() => switchMode(false)}
          >
            Sign in
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={creating}
            className={creating ? 'on' : ''}
            onClick={() => switchMode(true)}
          >
            Create account
          </button>
        </div>

        <div className="auth-heading">
          <h1>{creating ? 'Create your workspace' : 'Welcome back'}</h1>
          <p>
            {creating
              ? 'A private place for your subjects, papers and analysis. Only you can see them.'
              : 'Sign in to open your subjects, papers and analysis.'}
          </p>
        </div>

        {(error || sessionError) && (
          <div className="alert error" role="alert">
            {error || 'Could not check your session. Refresh to try again.'}
          </div>
        )}
        {message && (
          <div className="alert success" role="status">
            {message}
          </div>
        )}

        <form className="auth-form" onSubmit={(event) => void submit(event)}>
          {creating && (
            <label className="field">
              <span>Name</span>
              <input name="name" autoComplete="name" maxLength={100} placeholder="Your name" required />
            </label>
          )}
          <label className="field">
            <span>Email</span>
            <input name="email" type="email" autoComplete="email" placeholder="you@example.com" required />
          </label>
          <label className="field">
            <span>Password</span>
            <span className="password-wrap">
              <input
                key={String(creating)}
                name="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete={creating ? 'new-password' : 'current-password'}
                minLength={8}
                placeholder={creating ? 'At least 8 characters' : 'Your password'}
                required
              />
              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword((x) => !x)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                aria-pressed={showPassword}
              >
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </span>
            {creating && <em className="field-hint">Use 8 or more characters.</em>}
          </label>
          {mustAgree && <HostedNotice checked={agreed} onChange={setAgreed} />}
          <button className="btn primary lg auth-submit" disabled={pending || (mustAgree && !agreed)}>
            {pending && <span className="spinner small" aria-hidden="true" />}
            {pending
              ? 'Please wait…'
              : creating
                ? mustAgree
                  ? 'Accept and create account'
                  : 'Create account'
                : 'Sign in'}
          </button>
        </form>

        <InstallApp className="auth-install" />
        {/* Sign-in has the "Sign up first" box at the top instead. */}
        {creating && (
          <p className="auth-switch">
            Already have an account?{' '}
            <button type="button" className="link" disabled={pending} onClick={() => switchMode(false)}>
              Sign in
            </button>
          </p>
        )}
      </div>
    </AuthLayout>
  )
}

export default function AuthGate() {
  return (
    <>
      <Gate />
      <ServerToast />
    </>
  )
}

function Gate() {
  const [client, setClient] = useState<AuthClient | null>()
  const [site, setSite] = useState<Site>({ notice: false })
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    void api
      .health()
      .then(({ auth_url, ocr_url, hosted_notice, photos }) => {
        if (active) {
          setOcrHelper(ocr_url)
          setPhotosAllowed(photos)
          setSite({ notice: Boolean(hosted_notice) })
          const authClient = auth_url ? createClient(auth_url) : null
          setClient(() => authClient)
        }
      })
      .catch(() => {
        if (active) setError('Could not reach PYQ Lens. The server may be waking up; refresh in a minute.')
      })
    return () => {
      active = false
    }
  }, [])
  if (error) {
    return (
      <AuthLayout>
        <div className="auth-card auth-waiting" role="alert">
          <p>{error}</p>
          <button className="btn" type="button" onClick={() => window.location.reload()}>
            Refresh
          </button>
        </div>
      </AuthLayout>
    )
  }
  if (client === undefined) return <Waiting text="Connecting to PYQ Lens… (a sleeping server can take up to a minute)" />
  return client === null ? <App /> : <Account client={client} site={site} />
}
