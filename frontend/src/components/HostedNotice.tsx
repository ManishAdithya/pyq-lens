// On the shared website photos are slow (Render Free has a small share of one
// CPU). People acknowledge that once (per browser) before using it. A local
// copy never shows this (see PYQ_HOSTED_NOTICE on the server).

const KEY = 'pyq-lens-hosted-notice-v1'

export const LOCAL_GUIDE = 'https://github.com/ManishAdithya/pyq-lens#run-it-on-your-computer'
export const AI_PROMPT = 'https://github.com/ManishAdithya/pyq-lens#let-an-ai-set-it-up-for-you'

export function noticeAccepted(): boolean {
  try {
    return localStorage.getItem(KEY) === 'accepted'
  } catch {
    return false
  }
}

export function acceptNotice() {
  try {
    localStorage.setItem(KEY, 'accepted')
  } catch {
    // Private mode without storage: they will be asked again next time.
  }
}

export default function HostedNotice({
  checked,
  onChange,
}: {
  checked: boolean
  onChange: (checked: boolean) => void
}) {
  return (
    <section className="hosted-notice" aria-labelledby="hosted-notice-title">
      <h2 id="hosted-notice-title">PDFs are fine, photos are slow</h2>
      <p>
        Uploading PYQs as PDFs is not an issue, but if you have them as pictures, each picture takes 20–40 seconds to
        process here. It's better to host PYQ Lens on your own computer: the{' '}
        <a href={LOCAL_GUIDE} target="_blank" rel="noreferrer">
          instructions are on the GitHub page
        </a>{' '}
        and it's very easy to set up.
      </p>
      <div className="hosted-notice-links">
        <a href={LOCAL_GUIDE} target="_blank" rel="noreferrer">
          <span aria-hidden="true">💻</span> Step-by-step setup guide
        </a>
        <a href={AI_PROMPT} target="_blank" rel="noreferrer">
          <span aria-hidden="true">🤖</span> Too lazy to set up? Copy a prompt for your AI
        </a>
      </div>
      <label className="hosted-notice-accept">
        <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
        <span>I understand.</span>
      </label>
    </section>
  )
}
