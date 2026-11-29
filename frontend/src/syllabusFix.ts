// Put back the line breaks a pasted syllabus lost.
//
// AI chat apps (NotebookLM in particular) show the syllabus with one topic per
// line, but their copy button hands over Markdown with the line breaks gone:
//
//   Unit 1: Basics of ... Architecture Basics of embedded systems: microprocessors,
//   ..., RTOS ARM Cortex-M4 architecture: registers, ..., FPU Data processing ...
//
// The analysis reads one topic per line, so that arrives as a single topic. This
// splits it again:
//
// 1. Explicit separators win: "; " at the end of each item, or "- " list markers.
// 2. Otherwise "Unit N:" starts a unit, and each further "<name>:" starts a
//    topic. The only guesswork is where the last keyword before a colon ends and
//    the next topic name begins ("..., FPU Data processing instructions:"). Topic
//    names are written in sentence case, so the name starts at the last
//    Capitalised word before the colon ("Data"), together with any acronym
//    glued in front of it ("ARM Cortex-M4 architecture"), as long as at least
//    one word is left for the keyword list.
//
// The result is a suggestion; the user sees it in the box before saving.

const UNIT = /\b(?:unit|module|chapter)\s*[-:]?\s*(?:\d+|[ivx]+)\b\s*[-:.]/gi
const IS_CAP = /^[A-Z][a-z]/ // "Data", "Cortex-M4"
const IS_ACRONYM = /^[A-Z0-9][A-Z0-9_+-]*$/ // "FPU", "ARM", "B", "USART_CR1"
const IS_NEUTRAL = /\/|^[^A-Za-z]/ // "I/O", "3", "(a)": say nothing about case
// CR LF, CR, and the Unicode line / paragraph / next-line separators some apps copy.
const LINE_BREAKS = new RegExp(`\r\n?|[${String.fromCharCode(0x2028, 0x2029, 0x85)}]`, 'g')

/** Several units or topics on one line (a line break was lost somewhere). */
export function looksRunTogether(text: string): boolean {
  return text.split('\n').some((line) => {
    const units = line.match(UNIT)?.length ?? 0
    const colons = line.split(':').length - 1
    return units >= 2 || colons >= 3
  })
}

/** Line breaks of every kind, and Markdown escapes ("USART\_CR1"), made plain. */
export function cleanPaste(text: string): string {
  return text.replace(LINE_BREAKS, '\n').replace(/\\([_*`#[\]()~>|-])/g, '$1')
}

/** Split every run-together line; other lines are kept as they are. */
export function repairSyllabus(text: string): string {
  return cleanPaste(text)
    .split('\n')
    .flatMap((line) => (looksRunTogether(line) ? splitLine(line) : [line]))
    .join('\n')
}

function splitLine(line: string): string[] {
  const colons = line.split(':').length - 1
  // 1. "Topic: a, b; Topic: c, d;" or "- Unit 1: X - Topic: a, b"
  if (colons >= 2 && /;\s*\S/.test(line)) {
    return line.split(/;\s*/).map(clean).filter(Boolean)
  }
  const dash = /(?:^|\s)-\s+(?=[A-Z])/g
  if (colons >= 2 && (line.match(dash)?.length ?? 0) >= 2) {
    return line.split(dash).map(clean).filter(Boolean)
  }
  // 2. Units, then topics within each unit.
  return splitAtUnits(line).flatMap(splitTopics)
}

function clean(s: string): string {
  return s.replace(/\s+/g, ' ').replace(/^[-*•\s]+/, '').trim()
}

function splitAtUnits(line: string): string[] {
  const starts = [...line.matchAll(UNIT)].map((m) => m.index ?? 0)
  if (!starts.length || starts[0] !== 0) starts.unshift(0)
  return starts
    .map((s, i) => line.slice(s, starts[i + 1] ?? line.length))
    .map(clean)
    .filter(Boolean)
}

/** "Unit 1: Title Name one: a, b Name two: c" -> ["Unit 1: Title", "Name one: a, b", "Name two: c"] */
function splitTopics(part: string): string[] {
  const heading = part.match(/^(?:unit|module|chapter)\s*[-:]?\s*(?:\d+|[ivx]+)\b\s*[-:.]\s*/i)
  const lines: string[] = []
  let head = heading ? heading[0].trim() : '' // "Unit 1:" waiting for its title
  let rest = heading ? part.slice(heading[0].length) : part
  let pending = '' // "Name:" waiting for its keywords
  for (;;) {
    const colon = rest.indexOf(':')
    if (colon < 0) break
    const before = rest.slice(0, colon)
    // The keyword list (or unit title) ends where the next topic name begins.
    // In a keyword list only the text after the last comma can hold that boundary.
    const comma = head ? -1 : before.lastIndexOf(',')
    const words = before.slice(comma + 1).trim().split(/\s+/)
    const k = nameStart(words)
    if (k <= 0) break // no room for both: leave the rest as it is
    const tail = `${before.slice(0, comma + 1)} ${words.slice(0, k).join(' ')}`.trim()
    if (head) lines.push(`${head} ${tail}`)
    else if (pending) lines.push(`${pending} ${tail}`)
    else lines.push(tail) // text before the first topic: keep it on its own line
    head = ''
    pending = `${words.slice(k).join(' ')}:`
    rest = rest.slice(colon + 1)
  }
  const last = clean(rest)
  if (head) lines.push(`${head} ${last}`.trim())
  else if (pending) lines.push(`${pending} ${last}`.trim())
  else if (last) lines.push(last)
  return lines.map(clean).filter(Boolean)
}

/** Index in `words` where the topic name starts (0 means it can't be split off). */
function nameStart(words: string[]): number {
  const n = words.length
  for (let i = n - 1; i >= 1; i--) {
    if (!IS_CAP.test(words[i])) continue
    // "...Peripheral Interfacing GPIO configuration": inside a Title Case run
    // (a unit title), a name that starts with an acronym begins after it. Not
    // after a keyword acronym: "..., LSL Advanced ARM instructions".
    const next = words.slice(i + 1).find((w) => !IS_NEUTRAL.test(w))
    if (next && IS_ACRONYM.test(next) && IS_CAP.test(words[i - 1])) return i + 1
    // "...architecture ARM Cortex-M4 architecture": take acronyms in front of
    // the name with it, but leave at least one word for the keyword before.
    let k = i
    while (k - 1 >= 1 && IS_ACRONYM.test(words[k - 1])) k--
    return k
  }
  // No Capitalised word ("sampling I/O synchronization methods"): start at the
  // first word that begins with a capital letter, if any.
  for (let i = 1; i < n; i++) if (/^[A-Z]/.test(words[i])) return i
  return n > 1 ? n - 1 : 0
}
