import { useState } from 'react'
import { platform, promptInstall, useInstallState } from '../install'
import Icon from './Icon'

const STEPS: Record<ReturnType<typeof platform>, string[]> = {
  ios: [
    'Open this page in Safari.',
    'Tap the Share button (the square with an arrow).',
    'Choose “Add to Home Screen”, then tap Add.',
  ],
  android: ['Open the browser menu (⋮ at the top right).', 'Tap “Install app” or “Add to Home screen”.'],
  'mac-safari': ['In the menu bar, choose File → Add to Dock.', 'Click Add.'],
  firefox: [
    'Firefox on a computer can’t install web apps.',
    'Open this page in Chrome or Edge and click the install icon at the right of the address bar.',
  ],
  other: [
    'Look for the install icon at the right of the address bar, or open the browser menu (⋮).',
    'Choose “Install PYQ Lens” or “Add to Home screen”.',
  ],
}

/**
 * "Install app" button. Opens the browser's install dialog where there is one
 * (Chrome, Edge, Android); elsewhere shows the steps for that browser.
 * Hidden when PYQ Lens is already running as an installed app.
 */
export default function InstallApp({ className = '' }: { className?: string }) {
  const state = useInstallState()
  const [help, setHelp] = useState(false)
  if (state === 'installed') return null

  async function install() {
    if (!(await promptInstall())) setHelp((x) => !x)
  }

  return (
    <div className={`install-app ${className}`}>
      <button type="button" className="btn install-btn" onClick={() => void install()} aria-expanded={help}>
        <Icon name="install" size={16} /> Install app
      </button>
      {help && (
        <div className="install-help" role="note">
          <strong>Add PYQ Lens to your phone or computer</strong>
          <ol>
            {STEPS[platform()].map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          <span>It opens in its own window, like any other app.</span>
        </div>
      )}
    </div>
  )
}
