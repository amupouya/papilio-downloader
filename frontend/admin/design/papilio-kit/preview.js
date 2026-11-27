const glyphs = [
  ['link', 'لینک'], ['routing', 'مسیریابی'], ['queue', 'صف'], ['download', 'دانلود'], ['convert', 'تبدیل'],
  ['inspect', 'بررسی فایل'], ['video', 'ویدیو'], ['audio', 'صوت'], ['album', 'آلبوم'], ['search', 'جست‌وجو'],
  ['deliver', 'تحویل'], ['bot', 'بات'], ['webhook', 'وب‌هوک'], ['storage', 'ذخیره‌سازی'], ['analytics', 'آمار'],
  ['document', 'متن و سند'], ['shield', 'دسترسی'], ['complete', 'انجام شد'], ['error', 'خطا'], ['person', 'کاربر'],
]

const grid = document.querySelector('#icon-grid')
for (const [id, title] of glyphs) {
  const href = './icons/' + id + '.svg'
  const tile = document.createElement('a')
  tile.className = 'icon-tile'
  tile.href = href
  tile.download = id + '.svg'
  tile.ariaLabel = 'دریافت آیکون ' + title
  const avatar = document.createElement('img')
  avatar.src = href
  avatar.alt = ''
  avatar.width = avatar.height = 24
  const text = document.createElement('span')
  text.textContent = title
  tile.append(avatar, text)
  grid.append(tile)
}

for (const input of document.querySelectorAll('[name="size"]')) {
  input.addEventListener('change', () => grid.style.setProperty('--preview-size', input.value + 'px'))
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
