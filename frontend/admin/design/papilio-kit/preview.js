const glyphs = [
  ['link', 'لینک'], ['routing', 'مسیریابی'], ['queue', 'صف'], ['download', 'دانلود'], ['convert', 'تبدیل'],
  ['inspect', 'بررسی فایل'], ['video', 'ویدیو'], ['audio', 'صوت'], ['album', 'آلبوم'], ['search', 'جست‌وجو'],
  ['deliver', 'تحویل'], ['bot', 'بات'], ['webhook', 'وب‌هوک'], ['storage', 'ذخیره‌سازی'], ['analytics', 'آمار'],
  ['document', 'متن و سند'], ['shield', 'دسترسی'], ['complete', 'انجام شد'], ['error', 'خطا'], ['person', 'کاربر'],
]

const grid = document.querySelector('#icon-grid')
const iconExamples = document.querySelector('#icon-examples')
const iconSection = document.querySelector('#icons')
const svgNamespace = 'http://www.w3.org/2000/svg'

function icon(id) {
  const graphic = document.createElementNS(svgNamespace, 'svg')
  graphic.setAttribute('viewBox', '0 0 24 24')
  graphic.setAttribute('aria-hidden', 'true')
  graphic.classList.add('gallery-icon')
  const symbol = document.createElementNS(svgNamespace, 'use')
  symbol.setAttribute('href', './icons/sprite.svg#papilio-' + id)
  graphic.append(symbol)
  return graphic
}

for (const [id, title] of glyphs) {
  const href = './icons/' + id + '.svg'
  const tile = document.createElement('a')
  tile.className = 'icon-tile'
  tile.href = href
  tile.download = id + '.svg'
  tile.ariaLabel = 'دریافت آیکون ' + title
  const text = document.createElement('span')
  text.textContent = title
  tile.append(icon(id), text)
  grid.append(tile)
}

for (const [id, title] of [
  ['link', 'افزودن لینک'], ['download', 'دانلود'], ['queue', 'در صف'], ['complete', 'انجام شد'], ['error', 'خطا'],
]) {
  const example = document.createElement('li')
  example.dataset.icon = id
  const label = document.createElement('span')
  label.textContent = title
  example.append(icon(id), label)
  iconExamples.append(example)
}

for (const input of document.querySelectorAll('[name="size"]')) {
  input.addEventListener('change', () => grid.style.setProperty('--preview-size', input.value + 'px'))
}
for (const input of document.querySelectorAll('[name="icon-theme"]')) {
  input.addEventListener('change', () => { iconSection.dataset.theme = input.value })
}

const control = document.querySelector('#motion-toggle')
const animations = document.querySelectorAll('.motion-art')
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
let paused = false

function updatePause() {
  const off = paused || reducedMotion.matches
  for (const animation of animations) {
    animation.contentDocument?.documentElement.classList.toggle('paused', off)
  }
  control.disabled = reducedMotion.matches
  control.setAttribute('aria-pressed', String(off))
  control.textContent = reducedMotion.matches ? 'حرکت طبق تنظیمات دستگاه غیرفعال است'
    : paused ? 'پخش انیمیشن‌ها' : 'توقف انیمیشن‌ها'
}

control.addEventListener('click', () => {
  paused = !paused
  updatePause()
})
for (const animation of animations) animation.addEventListener('load', updatePause)
reducedMotion.addEventListener('change', updatePause)
updatePause()
