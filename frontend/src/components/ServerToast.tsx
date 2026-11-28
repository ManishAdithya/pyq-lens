import { useServerStatus } from '../serverStatus'

/** Bottom-corner message while Render wakes the server up. */
export default function ServerToast() {
  const status = useServerStatus()
  if (status === 'ok') return null
  return (
    <div className={`server-toast ${status}`} role="status" aria-live="polite">
      {status === 'waking' ? (
        <>
          <span className="spinner small" aria-hidden="true" />
          <div>
            <strong>Render is waking up the server</strong>
            <span>
              PYQ Lens is hosted on Render's free plan, which sleeps when nobody uses it. Please wait about a minute;
              this page carries on by itself.
            </span>
          </div>
        </>
      ) : (
        <div>
          <strong>The server is ready</strong>
        </div>
      )}
    </div>
  )
}
