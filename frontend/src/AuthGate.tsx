import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createAuthClient } from '@neon/auth'
import { BetterAuthReactAdapter } from '@neon/auth/react/adapters'
import { api, setTokenProvider } from './api'
import App from './App'
import { closeAllBatches } from './batchStore'
import { Logo } from './components/Icon'

function createClient(url: string) {
  const client = createAuthClient(url, { adapter: BetterAuthReactAdapter() })
  setTokenProvider(async () => (await client.$fetch<{ token: string }>('/token')).data?.token)
  return client
}

type AuthClient = ReturnType<typeof createClient>

function Account({ client }: { client: AuthClient }) {
  const { data, isPending, error: sessionError } = client.useSession()
  const user = data?.user
  const previousUser = useRef<string | undefined>(undefined)
  const [creating, setCreating] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (isPending) return
    if (previousUser.current && previousUser.current !== user?.id) closeAllBatches()
    previousUser.current = user?.id
  }, [isPending, user?.id])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const email = String(fields.get('email')).trim()
    const password = String(fields.get('password'))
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
        setMessage('Check your email for verification instructions, then sign in.')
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
      closeAllBatches()
      window.location.hash = '#/'
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-out failed.')
    } finally {
      setPending(false)
    }
  }

  if (user) {
    return <App key={user.id} account={{ name: user.name, signOut, pending, error }} />
  }
  if (isPending) return <main className="auth-shell" role="status">Checking your session…</main>
  return (
    <main className="auth-shell">
      <div className="auth-panel">
        <div className="brand"><Logo size={27} /><span>PYQ Lens</span></div>
        <h1>{creating ? 'Create your account' : 'Sign in'}</h1>
        <p className="muted">Upload past papers and see your analysis in your private workspace.</p>
        {(error || sessionError) && <p className="alert error" role="alert">{error || 'Could not check your session.'}</p>}
        {message && <p role="status">{message}</p>}
        <form className="auth-form" onSubmit={(event) => void submit(event)}>
          {creating && <label>Name<input name="name" autoComplete="name" maxLength={100} required /></label>}
          <label>Email<input name="email" type="email" autoComplete="email" required /></label>
          <label>Password<input key={String(creating)} name="password" type="password" autoComplete={creating ? 'new-password' : 'current-password'} minLength={8} required /></label>
          <button className="btn primary" disabled={pending}>{pending ? 'Please wait…' : creating ? 'Create account' : 'Sign in'}</button>
        </form>
        <button type="button" className="btn" disabled={pending} onClick={() => {
          setCreating(!creating)
          setError('')
          setMessage('')
        }}>{creating ? 'I already have an account' : 'Create an account'}</button>
      </div>
    </main>
  )
}

export default function AuthGate() {
  const [client, setClient] = useState<AuthClient | null>()
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    void api.health().then(({ auth_url }) => {
      if (active) {
        const authClient = auth_url ? createClient(auth_url) : null
        setClient(() => authClient)
      }
    }).catch(() => { if (active) setError('Could not reach PYQ Lens. Refresh to try again.') })
    return () => { active = false }
  }, [])
  if (error) return <main className="auth-shell" role="alert">{error}</main>
  if (client === undefined) return <main className="auth-shell" role="status">Connecting to PYQ Lens…</main>
  return client === null ? <App /> : <Account client={client} />
}
