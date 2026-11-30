// Build the landing page into dist/.
// The page itself is plain HTML/CSS/JS; this only copies it, plus the demo
// GIF and the logo from the main project, so they aren't stored twice in git.
//
// Deploying: push to main. The Vercel project is connected to the GitHub repo
// with Root Directory = site, so it runs this script (see vercel.json) and
// serves dist/. Pushes that don't touch site/, the demo GIF or the logo are
// skipped by the project's Ignored Build Step.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const repo = join(here, '..')
const dist = join(here, 'dist')

mkdirSync(dist, { recursive: true })
for (const entry of readdirSync(dist)) if (entry !== '.vercel') rmSync(join(dist, entry), { recursive: true, force: true })
mkdirSync(join(dist, 'assets'), { recursive: true })

// dist/ is deployed as plain static files: same headers, no build step.
const { buildCommand, outputDirectory, installCommand, ...staticConfig } = JSON.parse(
  readFileSync(join(here, 'vercel.json'), 'utf8'),
)
writeFileSync(join(dist, 'vercel.json'), JSON.stringify(staticConfig, null, 2))
// `vercel link` drops a .env.local (an access token) here; never upload it.
rmSync(join(dist, '.env.local'), { force: true })
writeFileSync(join(dist, '.vercelignore'), '.env*\n.gitignore\n')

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
