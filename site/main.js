// PYQ Lens landing page: small progressive enhancements, nothing required.
(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches

  // Intro, "snap a photo" (about 5 s). The inline script in <head> decides whether it plays.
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

    const phone = stage.querySelector('.ix-phone')
    const photo = stage.querySelector('.ix-photo')
    const brk = stage.querySelector('.ix-brk')
    const status = stage.querySelector('.ix-status')
    const say = (ms, text) => at(ms, () => (status.textContent = text))

    // 1. The phone comes up and the camera focuses on a paper.
    a(phone, [{ transform: 'translateY(900px) rotate(6deg)' }, { transform: 'none' }], { duration: 550 })
    a(photo, [{ filter: 'blur(6px)', transform: 'rotate(-3deg) scale(1.08)' }, { filter: 'blur(0px)', transform: 'rotate(-3deg) scale(1)' }], { delay: 350, duration: 600 })
    a(brk, [{ transform: 'scale(1.25)', opacity: 0 }, { transform: 'scale(.97)', opacity: 1, offset: 0.7 }, { transform: 'scale(1)', opacity: 1 }], { delay: 300, duration: 600 })
    say(400, 'Hold steady…')

    // 2. Click: the shutter and a white flash.
    a(stage.querySelector('.ix-shut'), [{ transform: 'scale(1)' }, { transform: 'scale(.82)', offset: 0.4 }, { transform: 'scale(1)' }], { delay: 1000, duration: 250 })
    a(stage.querySelector('.ix-flash'), [{ opacity: 0 }, { opacity: 0.95, offset: 0.15 }, { opacity: 0 }], { delay: 1080, duration: 350, easing: 'linear' })
    a(brk, [{ opacity: 1 }, { opacity: 0 }], { delay: 1100, duration: 150, fill: 'forwards' })
    say(1080, '')

    // 3. A scan line reads the photo and boxes each question.
    const scan = el('ix-scan', '', phone)
    a(scan, [
      { transform: 'translateY(0px)', opacity: 0 },
      { transform: 'translateY(20px)', opacity: 1, offset: 0.05 },
      { transform: 'translateY(380px)', opacity: 1, offset: 0.95 },
      { transform: 'translateY(390px)', opacity: 0 },
    ], { delay: 1350, duration: 900, easing: 'linear' })
    ;[0, 2, 4, 6, 8].forEach((line, k) => {
      const box = el('ix-box', '', phone)
      box.style.top = `${148 + line * 26}px`
      a(box, [{ opacity: 0, transform: 'scaleX(.6)' }, { opacity: 1, transform: 'none', offset: 0.3 }, { opacity: 1, transform: 'none', offset: 0.8 }, { opacity: 0, transform: 'none' }],
        { delay: 1450 + k * 140, duration: 900, easing: 'linear' })
      say(1500 + k * 140, `Reading… ${k + 1} question${k ? 's' : ''}`)
    })
    say(2280, '✓ 5 questions found')

    // 4. The phone moves aside and the questions fly out as cards.
    const phoneMoved = portrait ? 'translateY(-170px) scale(.62)' : 'translateX(-330px) rotate(-3deg)'
    a(phone, [{ transform: 'none' }, { transform: phoneMoved }], { delay: 2400, duration: 450, easing: INOUT, fill: 'forwards' })
    const qs = [
      ['Q1', 'Explain the four conditions for deadlock.', 'Deadlocks'],
      ['Q2', 'What is paging? Draw the page table.', 'Paging'],
      ['Q3', 'Describe the Banker’s algorithm.', 'Deadlocks'],
      ['Q4', 'Compare FCFS and Round Robin.', 'Scheduling'],
      ['Q5', 'How can deadlock be prevented?', 'Deadlocks'],
    ]
    const from = portrait ? [350, 330] : [400, 380]
    const cards = qs.map(([n, q, topic], k) => {
      const card = el('ix-card', `<span><b>${n}</b>${q}</span><em>${topic}</em>`)
      const x = portrait ? 40 : 860
      const y = portrait ? 860 + k * 128 : 160 + k * 118
      a(card, [{ transform: `translate(${from[0]}px, ${from[1]}px) scale(.3)`, opacity: 0 }, { transform: `translate(${x}px, ${y}px) scale(1)`, opacity: 1 }],
        { delay: 2550 + k * 90, duration: 500, easing: 'cubic-bezier(.2,1.1,.3,1)' })
      if (topic === 'Deadlocks') {
        a(card, [{ borderColor: '#2c2c33', boxShadow: '0 0 0 rgba(184,240,58,0)' }, { borderColor: '#b8f03a', boxShadow: '0 0 28px -4px rgba(184,240,58,.8)' }],
          { delay: 3150 + k * 40, duration: 300 })
        a(card.querySelector('em'), [{ background: 'transparent', color: '#8b8b94', borderColor: '#33333b' }, { background: '#b8f03a', color: '#09090b', borderColor: '#b8f03a' }],
          { delay: 3150 + k * 40, duration: 300 })
      } else {
        a(card.querySelector('span'), [{ opacity: 1 }, { opacity: 0.35 }], { delay: 3150 + k * 40, duration: 300 })
      }
      return { card, x, y }
    })
    const tag = el('ix-tag', 'Deadlocks ×3 · rising ↑<small>asked in 2019, 2022, 2024 and 2025</small>')
    const tx = portrait ? (SW - tag.offsetWidth) / 2 : 860
    const ty = portrait ? 690 : 40
    a(tag, [
      { opacity: 0, transform: `translate(${tx}px, ${ty + 14}px) scale(.8)` },
      { opacity: 1, transform: `translate(${tx}px, ${ty}px) scale(1)`, offset: 0.3, easing: BACK },
      { opacity: 1, transform: `translate(${tx}px, ${ty}px) scale(1)`, offset: 0.8 },
      { opacity: 0, transform: `translate(${tx}px, ${ty}px) scale(1)` },
    ], { delay: 3200, duration: 850, easing: 'linear' })

    // 5. Everything falls into one glowing point, which opens into the website.
    cards.forEach(({ card, x, y }, k) =>
      a(card, [{ transform: `translate(${x}px, ${y}px) scale(1)`, opacity: 1 }, { transform: `translate(${cx}px, ${cy}px) scale(0)`, opacity: 0 }],
        { delay: 3950 + k * 30, duration: 400, easing: IN, fill: 'forwards' }))
    const pc = portrait ? [450, 550] : [800, 450]
    a(phone, [{ transform: phoneMoved, opacity: 1 }, { transform: `translate(${cx - pc[0]}px, ${cy - pc[1]}px) scale(0)`, opacity: 0 }],
      { delay: 3950, duration: 400, easing: IN, fill: 'forwards' })
    const core = el('ix-core')
    a(core, [
      { transform: `translate(${cx}px, ${cy}px) scale(0)`, opacity: 0 },
      { transform: `translate(${cx}px, ${cy}px) scale(1.6)`, opacity: 1, offset: 0.5 },
      { transform: `translate(${cx}px, ${cy}px) scale(.8)`, opacity: 1, offset: 0.75 },
      { transform: `translate(${cx}px, ${cy}px) scale(3)`, opacity: 0 },
    ], { delay: 4100, duration: 550, easing: 'linear' })
    at(4250, () => root.classList.remove('intro-hold'))
    const r = Math.hypot(innerWidth, innerHeight) / 2 + 40
    if (window.CSS && CSS.registerProperty) a(ix, [{ '--ixr': '0px' }, { '--ixr': `${r}px` }], { delay: 4350, duration: 650, easing: INOUT })
    else a(ix, [{ opacity: 1 }, { opacity: 0 }], { delay: 4350, duration: 650 })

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
    at(5000, finish)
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
