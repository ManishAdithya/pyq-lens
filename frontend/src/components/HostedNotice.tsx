// The shared website runs on free plans, so it is slower and less dependable
// than a copy on your own computer. People accept these limits once (per
// browser) before using it. A local copy never shows this (see
// PYQ_HOSTED_NOTICE on the server).

const KEY = 'pyq-lens-hosted-notice-v1'

export const LOCAL_GUIDE = 'https://github.com/ManishAdithya/pyq-lens#run-it-on-your-computer'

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
  fastPhotos,
}: {
  checked: boolean
  onChange: (checked: boolean) => void
  /** True when an OCR helper is set up, so photos are usually quick. */
  fastPhotos: boolean
}) {
  return (
    <section className="hosted-notice" aria-labelledby="hosted-notice-title">
      <h2 id="hosted-notice-title">Before you use the shared website</h2>
      <ul>
        <li>
          {fastPhotos ? (
            <>
              <strong>Photos can be slow.</strong> They are read on a shared helper; when it is busy or asleep they
              are read on the free server instead, at 20–40 seconds each. PDFs are almost instant.
            </>
          ) : (
            <>
              <strong>PDFs are fine, photos are slow.</strong> Uploading PYQs as PDFs is not an issue, but if you have
              them as pictures, each picture takes 20–40 seconds to process here. It's better to host PYQ Lens on your
              own computer: the{' '}
              <a href={LOCAL_GUIDE} target="_blank" rel="noreferrer">
                instructions are on the GitHub page
              </a>{' '}
              and it's very easy to set up.
            </>
          )}
        </li>
        <li>
          <strong>It falls asleep.</strong> After 15 minutes with no visitors, the first visit takes about a minute.
        </li>
        <li>
          <strong>Free hosting, no guarantees.</strong> It can be down, hit its free limits, or lose data. There are no
          backups, so keep your own copies of your papers.
        </li>
        <li>
          <strong>Reading can be wrong.</strong> Questions, marks and topics are found automatically. Check each paper
          in the Papers tab. Handwritten papers read poorly.
        </li>
        <li>
          <strong>Patterns, not predictions.</strong> Past papers are a guide. Cover the whole syllabus.
        </li>
        <li>
          <strong>Your papers are stored online.</strong> The text of each paper is saved in a cloud database under
          your account. Photos are not kept. Don't upload anything private.
        </li>
      </ul>
      {fastPhotos && (
        <p className="hosted-notice-local">
          For much faster results, run PYQ Lens on your own computer:{' '}
          <a href={LOCAL_GUIDE} target="_blank" rel="noreferrer">
            setup guide on GitHub
          </a>
          .
        </p>
      )}
      <label className="hosted-notice-accept">
        <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
        <span>I have read these limits and accept them.</span>
      </label>
    </section>
  )
}
