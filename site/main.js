// PYQ Lens landing page: small progressive enhancements, nothing required.
(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches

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
