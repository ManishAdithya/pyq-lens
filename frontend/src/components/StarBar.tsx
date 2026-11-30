import { useState } from 'react'
import Icon from './Icon'

const REPO = 'https://github.com/ManishAdithya/pyq-lens'
const KEY = 'pyqlens.starBarHidden'

/** "Found PYQ Lens helpful? Star it on GitHub" bar. Can be closed for good. */
export default function StarBar() {
  const [hidden, setHidden] = useState(() => localStorage.getItem(KEY) === '1')
  if (hidden) return null

  function close() {
    localStorage.setItem(KEY, '1')
    setHidden(true)
  }

  return (
    <div className="star-bar" role="note">
      <span className="star-ico" aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <path d="M12 2.8l2.84 5.76 6.36.92-4.6 4.49 1.08 6.33L12 17.31l-5.68 2.99 1.08-6.33-4.6-4.49 6.36-.92z" />
        </svg>
      </span>
      <span className="star-text">
        <strong>Found PYQ Lens helpful?</strong> Star it on GitHub. It takes one click and helps other students find it.
      </span>
      <a className="btn primary small star-btn" href={REPO} target="_blank" rel="noreferrer">
        Star on GitHub ↗
      </a>
      <button type="button" className="icon-btn star-close" onClick={close} aria-label="Hide this message">
        <Icon name="close" size={16} />
      </button>
    </div>
  )
}
