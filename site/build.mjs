// Build the landing page into dist/.
// The page itself is plain HTML/CSS/JS; this only copies it, plus the demo
// GIF and the logo from the main project, so they aren't stored twice in git.
import { cpSync, existsSync, mkdirSync, rmSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const repo = join(here, '..')
const dist = join(here, 'dist')

rmSync(dist, { recursive: true, force: true })
mkdirSync(join(dist, 'assets'), { recursive: true })

for (const file of ['index.html', 'styles.css', 'main.js']) cpSync(join(here, file), join(dist, file))
cpSync(join(here, 'assets'), join(dist, 'assets'), { recursive: true })

const shared = [
  [join(repo, 'demo', 'pyq-lens-demo.gif'), join(dist, 'assets', 'demo.gif')],
  [join(repo, 'frontend', 'public', 'favicon.svg'), join(dist, 'favicon.svg')],
]
for (const [from, to] of shared) {
  if (!existsSync(from)) throw new Error(`Missing ${from}`)
  cpSync(from, to)
}
console.log('Built site/dist')
