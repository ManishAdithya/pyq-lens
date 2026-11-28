// Render's free plan puts the server to sleep after 15 minutes without
// visitors. Waking it takes about a minute, and while it wakes (or while a new
// version deploys) requests hang or get Render's own loading page instead of
// data. api.ts reports that here so a toast can tell people to wait.

import { useSyncExternalStore } from 'react'

export type ServerStatus = 'ok' | 'waking' | 'ready'

let status: ServerStatus = 'ok'
let readyTimer: ReturnType<typeof setTimeout> | undefined
const listeners = new Set<() => void>()

function set(next: ServerStatus) {
  if (next === status) return
  status = next
  listeners.forEach((l) => l())
}

/** A request is taking far longer than usual, or Render answered for the app. */
export function serverWaking() {
  clearTimeout(readyTimer)
  set('waking')
}

/** The server answered. If it had been waking, say so briefly. */
export function serverAnswered() {
  if (status !== 'waking') return
  set('ready')
  readyTimer = setTimeout(() => set('ok'), 3500)
}

export function useServerStatus(): ServerStatus {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
    () => status,
  )
}
