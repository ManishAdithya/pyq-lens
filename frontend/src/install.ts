// "Install as an app" (Progressive Web App). Chrome, Edge and Android
// browsers fire `beforeinstallprompt` once the page qualifies (manifest,
// icons, HTTPS); we keep that event so a button can open the install dialog
// later. Safari (iPhone, iPad, Mac) and Firefox never fire it, so the button
// shows how to add the app from the browser's own menu instead.
//
// This module is imported first in main.tsx: the event can fire before React
// has rendered any button.

import { useSyncExternalStore } from 'react'

interface InstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

export type InstallState =
  | 'installed' // running as the installed app, or just installed
  | 'ready' // the browser's install dialog can be opened
  | 'manual' // no dialog: show steps for this browser

let offer: InstallPromptEvent | null = null
let installed = false
const listeners = new Set<() => void>()
const notify = () => listeners.forEach((l) => l())

function runningAsApp(): boolean {
  return (
    window.matchMedia('(display-mode: standalone)').matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  )
}

window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault() // we show our own button instead of the mini-infobar
  offer = event as InstallPromptEvent
  notify()
})

window.addEventListener('appinstalled', () => {
  installed = true
  offer = null
  notify()
})

function state(): InstallState {
  if (installed || runningAsApp()) return 'installed'
  return offer ? 'ready' : 'manual'
}

export function useInstallState(): InstallState {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
    state,
  )
}

/** Open the browser's install dialog. Returns false if there is none. */
export async function promptInstall(): Promise<boolean> {
  if (!offer) return false
  const event = offer
  offer = null // each offer can be used once
  notify()
  await event.prompt()
  const { outcome } = await event.userChoice
  if (outcome === 'accepted') installed = true
  notify()
  return true
}

export type Platform = 'ios' | 'android' | 'mac-safari' | 'firefox' | 'other'

export function platform(): Platform {
  const ua = navigator.userAgent
  const iPadOS = navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1
  if (/iPhone|iPad|iPod/.test(ua) || iPadOS) return 'ios'
  if (/Android/.test(ua)) return 'android'
  if (/Firefox\//.test(ua)) return 'firefox'
  if (/Macintosh/.test(ua) && /Safari\//.test(ua) && !/Chrome|Chromium|Edg\//.test(ua)) return 'mac-safari'
  return 'other'
}
