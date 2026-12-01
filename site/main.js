// PYQ Lens landing page: small progressive enhancements, nothing required.
(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches

  // Intro, "asked 4 times" (about 6 s). The inline script in <head> decides whether it plays.
  const root = document.documentElement
  if (root.classList.contains('intro')) {
    try {
      playIntro()
    } catch {
      root.classList.remove('intro', 'intro-hold')
    }
  }

  function playIntro() {
    const ix = document.getElementById('intro')
    const stage = document.getElementById('ix-stage')
    const portrait = innerHeight > innerWidth
    const SW = portrait ? 900 : 1600
    const SH = portrait ? 1600 : 900
    const cx = SW / 2
    const cy = SH / 2
    stage.classList.toggle('portrait', portrait)
    const fit = () => {
      stage.style.transform = `scale(${Math.min(innerWidth / SW, innerHeight / SH)}) translate(-50%, -50%)`
    }
    fit()
    addEventListener('resize', fit)

    const OUT = 'cubic-bezier(.2,.8,.2,1)'
    const INOUT = 'cubic-bezier(.7,0,.3,1)'
    const BACK = 'cubic-bezier(.3,1.5,.5,1)'
    const IN = 'cubic-bezier(.6,0,.9,.4)'
    const anims = []
    const timers = []
    const a = (el, kf, o) => {
      const x = el.animate(kf, { fill: 'both', easing: OUT, ...o })
      anims.push(x)
      return x
    }
    const at = (ms, fn) => timers.push(setTimeout(fn, ms))
    const el = (cls, html = '', parent = stage) => {
      const d = document.createElement('div')
      d.className = cls
      d.innerHTML = html
      parent.appendChild(d)
      return d
    }

    const rnd = (lo, hi) => lo + Math.random() * (hi - lo)
    const svgEl = (tag, attrs, parent) => {
      const e = document.createElementNS('http://www.w3.org/2000/svg', tag)
      for (const k in attrs) e.setAttribute(k, attrs[k])
      parent.appendChild(e)
      return e
    }

    // 1. A rain of past-paper questions falls in 3D layers and freezes.
    const Q = 'Q3 (b) · 10 marks'
    const years = [2019, 2021, 2023, 2025]
    const repPos = portrait ? [[0.4, 0.2], [0.6, 0.38], [0.4, 0.62], [0.6, 0.8]] : [[0.2, 0.24], [0.75, 0.2], [0.27, 0.74], [0.74, 0.7]]
    const topics = ['Paging', 'Scheduling', 'Normalisation', 'Hashing', 'Semaphores', 'SQL joins', 'Turing machines', 'Sorting', 'Graphs', 'Caching', 'TCP', 'Trees']
    const decoys = ['Explain paging · 2021', 'Explain FIFO replacement · 2022', 'Explain semaphores · 2019', 'Define a deadlock · 2024', 'Explain thrashing · 2023']
    const FALL = 1300
    for (let i = 0; i < 30; i++) {
      const text = i < decoys.length ? decoys[i]
        : [`Q${1 + (i % 8)}${i % 3 ? '' : ' (a)'} · ${topics[i % topics.length]}`, `${topics[(i * 7) % topics.length]} · ${2018 + (i % 8)}`, `Unit ${1 + (i % 5)} · ${4 + (i % 4) * 2} marks`][i % 3]
      const z = Math.random()
      const q = el('ix-q', `<span>${text}</span>`)
      q.style.zIndex = Math.round(z * 10)
      const s = 0.55 + 0.7 * z
      const blur = (1 - z) * 5
      const op = 0.25 + 0.6 * z
      const x = rnd(-0.05, 0.85) * SW
      const y = rnd(0.02, 0.95) * SH
      const fall = SH * (0.3 + 0.5 * z)
      const pos = (yy, o, b = blur, xx = x) => ({ transform: `translate(${xx}px, ${yy}px) scale(${s})`, opacity: o, filter: `blur(${b}px)` })
      a(q, [pos(y - fall, 0), { ...pos(y - fall * 0.6, op), offset: 0.25 }, pos(y, op)], { duration: FALL, easing: 'cubic-bezier(.2,.6,.3,1)' })
      a(q, [pos(y, op), pos(y, op * 0.3)], { delay: 1500, duration: 600, fill: 'forwards' })
      a(q, [pos(y, op * 0.3), pos(y + SH * 0.5, 0, blur + 4, x + rnd(-20, 20))], { delay: 3300 + rnd(0, 250), duration: 700, easing: IN, fill: 'forwards' })
    }
    // The same question, asked in four different years.
    const reps = years.map((year, k) => {
      const q = el('ix-q ix-rep', `<span><b>${year}</b>${Q}</span>`)
      q.style.zIndex = 15
      const w = q.offsetWidth
      const h = q.offsetHeight
      const px = repPos[k][0] * SW
      const py = repPos[k][1] * SH
      const x = px - w / 2
      const y = py - h / 2
      a(q, [{ transform: `translate(${x}px, ${y - SH * 0.7}px)`, opacity: 0 }, { transform: `translate(${x}px, ${y - SH * 0.42}px)`, opacity: 0.9, offset: 0.25 },
        { transform: `translate(${x}px, ${y}px)`, opacity: 0.9 }], { delay: k * 60, duration: FALL, easing: 'cubic-bezier(.2,.6,.3,1)' })
      return { q, x, y, px, py, w, h }
    })

    // 2. A lens hops to every copy; a counter keeps score and a line links each find to the last.
    const R = 88
    const ring = el('ix-ring')
    Object.assign(ring.style, { width: `${2 * R}px`, height: `${2 * R}px`, marginLeft: `${-R}px`, marginTop: `${-R}px`, zIndex: 20 })
    const t0 = 1150
    const t1 = 3200
    const kf = []
    const key = (t, x, y, sc, o, easing = 'cubic-bezier(.6,0,.3,1)') => kf.push({ transform: `translate(${x}px, ${y}px) scale(${sc})`, opacity: o, offset: (t - t0) / (t1 - t0), easing })
    key(t0, cx, cy, 0.2, 0, BACK)
    key(1350, cx, cy, 1, 1)
    const found = reps.map((r, k) => {
      const t = 1600 + k * 400
      key(t, r.px, r.py, 1.15, 1, 'ease-out')
      key(t + 120, r.px, r.py, 1, 1)
      return t
    })
    key(t1, cx, cy, 0.4, 0)
    a(ring, kf, { delay: t0, duration: t1 - t0, easing: 'linear' })

    const counter = el('ix-count', '<b>ASKED 0 TIMES</b><span></span>')
    counter.style.zIndex = 21
    counter.style.top = portrait ? '40px' : '34px'
    const cb = counter.querySelector('b')
    const cs = counter.querySelector('span')
    a(counter, [{ opacity: 0, transform: 'translate(-50%, -14px)' }, { opacity: 1, transform: 'translate(-50%, 0)' }], { delay: 1300, duration: 300 })
    const svg = svgEl('svg', { class: 'ix-links', viewBox: `0 0 ${SW} ${SH}`, width: SW, height: SH }, stage)
    svg.style.zIndex = 14
    reps.forEach((r, k) => {
      const t = found[k]
      a(r.q.firstChild, [
        { background: '#111114', color: '#c4c4cc', borderColor: '#3a3a44', transform: 'scale(1)', boxShadow: '0 0 0 rgba(184,240,58,0)' },
        { background: '#b8f03a', color: '#09090b', borderColor: '#b8f03a', transform: 'scale(1.18)', boxShadow: '0 0 46px rgba(184,240,58,.8)', offset: 0.4 },
        { background: '#b8f03a', color: '#09090b', borderColor: '#b8f03a', transform: 'scale(1)', boxShadow: '0 0 22px rgba(184,240,58,.5)' },
      ], { delay: t, duration: 450, easing: 'ease-out' })
      at(t, () => {
        cb.textContent = `ASKED ${k + 1} TIME${k ? 'S' : ''}`
        cs.textContent = years.slice(0, k + 1).join(' · ')
        counter.animate([{ transform: 'translate(-50%, 0) scale(1.15)' }, { transform: 'translate(-50%, 0) scale(1)' }], { duration: 250, easing: 'ease-out' })
      })
      if (k) {
        const p = reps[k - 1]
        const line = svgEl('line', { x1: p.px, y1: p.py, x2: r.px, y2: r.py, stroke: '#b8f03a', 'stroke-width': 4, 'stroke-linecap': 'round',
          pathLength: 1, 'stroke-dasharray': 1, filter: 'drop-shadow(0 0 8px #b8f03a)' }, svg)
        a(line, [{ strokeDashoffset: 1, opacity: 1 }, { strokeDashoffset: 0, opacity: 1, offset: 0.2 }, { strokeDashoffset: 0, opacity: 1, offset: 0.8 }, { strokeDashoffset: 0, opacity: 0 }],
          { delay: t - 250, duration: 3700 - t, easing: 'linear' })
      }
    })

    // 3. The counter glides to the centre and grows; a box draws itself around it and the years pop in below.
    const S2 = 1.7
    const bw = cb.offsetWidth
    const bh = cb.offsetHeight
    const top = parseFloat(counter.style.top)
    const midY = cy - 45 // centre of the counter once it has moved
    const dy = midY - top - (bh * S2) / 2
    counter.style.transformOrigin = '50% 0'
    reps.forEach((r, k) => a(r.q, [
      { transform: `translate(${r.x}px, ${r.y}px)`, opacity: 0.9 },
      { transform: `translate(${cx - r.w / 2}px, ${midY - r.h / 2}px) scale(.6)`, opacity: 0 },
    ], { delay: 3350 + k * 40, duration: 650, easing: 'cubic-bezier(.6,0,.3,1)', fill: 'forwards' }))
    a(cs, [{ opacity: 1 }, { opacity: 0 }], { delay: 3400, duration: 200, fill: 'forwards' })
    a(counter, [{ transform: 'translate(-50%, 0) scale(1)' }, { transform: `translate(-50%, ${dy}px) scale(${S2})` }],
      { delay: 3450, duration: 700, easing: INOUT, fill: 'forwards' })
    const yrs = el('ix-years', years.map((y) => `<i>${y}</i>`).join(''))
    yrs.style.zIndex = 22
    const yw = yrs.offsetWidth
    const yh = yrs.offsetHeight
    const yTop = midY + (bh * S2) / 2 + 34
    yrs.style.transform = `translate(${cx - yw / 2}px, ${yTop}px)`
    yrs.querySelectorAll('i').forEach((tag, k) =>
      a(tag, [{ opacity: 0, transform: 'translateY(14px) scale(.6)' }, { opacity: 1, transform: 'none' }], { delay: 4450 + k * 120, duration: 380, easing: BACK }))
    const boxW = Math.max(bw * S2, yw) + 110
    const boxTop = midY - (bh * S2) / 2 - 38
    const boxH = yTop + yh + 38 - boxTop
    const frame = svgEl('svg', { class: 'ix-links', viewBox: `0 0 ${SW} ${SH}`, width: SW, height: SH }, stage)
    frame.style.zIndex = 19
    frame.style.transformOrigin = `${cx}px ${midY}px`
    const box = svgEl('rect', { x: cx - boxW / 2, y: boxTop, width: boxW, height: boxH, rx: 26, fill: '#111114', 'fill-opacity': 0,
      stroke: '#b8f03a', 'stroke-width': 3, pathLength: 1, 'stroke-dasharray': 1, filter: 'drop-shadow(0 0 14px rgba(184,240,58,.7))' }, frame)
    a(box, [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], { delay: 4100, duration: 500, easing: 'cubic-bezier(.5,0,.3,1)' })
    a(box, [{ fillOpacity: 0 }, { fillOpacity: 0.92 }], { delay: 4250, duration: 400 })

    // 4. It all collapses into a flash, which opens into the website.
    const shrink = { delay: 5200, duration: 320, easing: IN, fill: 'forwards' }
    a(counter, [{ transform: `translate(-50%, ${dy}px) scale(${S2})`, opacity: 1 }, { transform: `translate(-50%, ${dy + (bh * S2) / 2}px) scale(0)`, opacity: 0 }], shrink)
    a(frame, [{ transform: 'scale(1)', opacity: 1 }, { transform: 'scale(.2)', opacity: 0 }], shrink)
    yrs.style.transformOrigin = `${yw / 2}px ${midY - yTop}px`
    a(yrs, [{ transform: `translate(${cx - yw / 2}px, ${yTop}px) scale(1)`, opacity: 1 }, { transform: `translate(${cx - yw / 2}px, ${yTop}px) scale(.2)`, opacity: 0 }], shrink)
    const core = el('ix-core')
    core.style.zIndex = 23
    a(core, [
      { transform: `translate(${cx}px, ${midY}px) scale(0)`, opacity: 0 },
      { transform: `translate(${cx}px, ${midY}px) scale(2.2)`, opacity: 1, offset: 0.35 },
      { transform: `translate(${cx}px, ${midY}px) scale(6)`, opacity: 0 },
    ], { delay: 5350, duration: 550, easing: 'linear' })
    at(5450, () => root.classList.remove('intro-hold'))
    const r = Math.hypot(innerWidth, innerHeight) / 2 + 40
    if (window.CSS && CSS.registerProperty) a(ix, [{ '--ixr': '0px' }, { '--ixr': `${r}px` }], { delay: 5550, duration: 650, easing: INOUT })
    else a(ix, [{ opacity: 1 }, { opacity: 0 }], { delay: 5550, duration: 650 })

    let finished = false
    const finish = () => {
      if (finished) return
      finished = true
      timers.forEach(clearTimeout)
      anims.forEach((x) => x.cancel())
      removeEventListener('resize', fit)
      removeEventListener('keydown', skipKey)
      root.classList.remove('intro', 'intro-hold')
      ix.remove()
      try {
        sessionStorage.setItem('pyq-intro', '1')
      } catch {}
    }
    const skip = () => {
      if (finished) return
      root.classList.remove('intro-hold')
      timers.forEach(clearTimeout)
      ix.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 250, fill: 'forwards' }).finished.then(finish, finish)
    }
    // Any real key skips it, but not a modifier (Ctrl+R to reload) or a key held from before the page loaded.
    const started = performance.now()
    const skipKey = (e) => {
      if (e.repeat || performance.now() - started < 400 || ['Shift', 'Control', 'Alt', 'Meta', 'Tab', 'CapsLock'].includes(e.key)) return
      skip()
    }
    at(6200, finish)
    ix.addEventListener('click', skip)
    addEventListener('keydown', skipKey)
  }

  // Nav: solid background once the page scrolls.
  const nav = document.getElementById('nav')
  const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 12)
  onScroll()
  window.addEventListener('scroll', onScroll, { passive: true })

  // Mobile menu.
  const menu = document.getElementById('menu')
  const links = document.getElementById('nav-links')
  const setMenu = (open) => {
    menu.setAttribute('aria-expanded', String(open))
    menu.setAttribute('aria-label', open ? 'Close menu' : 'Open menu')
    links.classList.toggle('open', open)
  }
  menu.addEventListener('click', () => setMenu(menu.getAttribute('aria-expanded') !== 'true'))
  links.addEventListener('click', (e) => e.target.closest('a') && setMenu(false))

  // Reveal on scroll, staggered within each group of siblings.
  const items = document.querySelectorAll('.reveal')
  if (reduce || !('IntersectionObserver' in window)) {
    items.forEach((el) => el.classList.add('in'))
  } else {
    items.forEach((el) => {
      const group = [...el.parentElement.children].filter((c) => c.classList.contains('reveal'))
      el.style.setProperty('--d', `${Math.min(group.indexOf(el), 6) * 0.08}s`)
    })
    const io = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add('in')
            io.unobserve(e.target)
          }
        }),
      { rootMargin: '0px 0px -8% 0px', threshold: 0.08 },
    )
    items.forEach((el) => io.observe(el))
  }

  // Hero screenshot: tilted back at first, flattens as you scroll to it.
  const tilt = document.getElementById('tilt')
  if (tilt && !reduce) {
    const update = () => {
      const r = tilt.getBoundingClientRect()
      const t = Math.min(Math.max(1 - (r.top - window.innerHeight * 0.18) / (window.innerHeight * 0.62), 0), 1)
      tilt.style.transform = `rotateX(${(18 * (1 - t)).toFixed(2)}deg) scale(${(0.94 + 0.06 * t).toFixed(3)})`
    }
    update()
    window.addEventListener('scroll', () => requestAnimationFrame(update), { passive: true })
    window.addEventListener('resize', update)
  }

  // Feature cards: a soft lime spotlight follows the pointer.
  document.querySelectorAll('.card').forEach((card) =>
    card.addEventListener('pointermove', (e) => {
      const r = card.getBoundingClientRect()
      card.style.setProperty('--mx', `${e.clientX - r.left}px`)
      card.style.setProperty('--my', `${e.clientY - r.top}px`)
    }),
  )

  // Copy the setup prompt.
  const copy = document.getElementById('copy')
  const prompt = document.getElementById('prompt').innerHTML.trim()
  const text = new DOMParser().parseFromString(prompt, 'text/html').documentElement.textContent
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(text)
    } catch {
      const ta = Object.assign(document.createElement('textarea'), { value: text })
      ta.style.cssText = 'position:fixed;opacity:0'
      document.body.appendChild(ta)
      ta.select()
      document.execCommand('copy')
      ta.remove()
    }
    const label = copy.querySelector('span')
    copy.classList.add('done')
    label.textContent = 'Copied! Paste it into your AI'
    setTimeout(() => {
      copy.classList.remove('done')
      label.textContent = 'Copy prompt'
    }, 2600)
  })

  // Chat preview: the AI "types" its first reply when the box scrolls into view.
  const bot = document.getElementById('bot')
  const reply = [
    ['Sure! First, which computer are you on: ', false],
    ['Windows, macOS or Linux', true],
    ['?\nThen open PowerShell and run ', false],
    ['git --version', true],
    [' so we can check what you already have.', false],
  ]
  const typeReply = () => {
    bot.textContent = ''
    if (reduce) {
      reply.forEach(([s, bold]) => bot.append(bold ? Object.assign(document.createElement('b'), { textContent: s }) : s))
      return
    }
    let part = 0
    let i = 0
    let node = null
    const tick = () => {
      if (part >= reply.length) return
      const [s, bold] = reply[part]
      if (!node) {
        node = bold ? document.createElement('b') : document.createTextNode('')
        bot.append(node)
      }
      node.textContent += s[i++]
      if (i >= s.length) {
        part++
        i = 0
        node = null
      }
      setTimeout(tick, 18 + Math.random() * 30)
    }
    setTimeout(tick, 900)
  }
  if ('IntersectionObserver' in window) {
    const chatIo = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        chatIo.disconnect()
        typeReply()
      }
    }, { threshold: 0.5 })
    chatIo.observe(document.getElementById('chat'))
  } else {
    typeReply()
  }
})()
