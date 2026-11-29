const cachePrefix = 'papilio-mini-app-offline-'
const cacheName = cachePrefix + 'v2'
const scope = new URL(self.registration.scope)
const offline = new URL('offline.html', scope)
const mark = new URL('papilio.svg', scope)

self.addEventListener('install', event => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.addAll([offline.href, mark.href])))
})

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(names => Promise.all(names
    .filter(name => name.startsWith(cachePrefix) && name !== cacheName)
    .map(name => caches.delete(name)))).then(() => self.clients.claim()))
})

self.addEventListener('fetch', event => {
  const { request } = event
  if (request.method !== 'GET') return
  const url = new URL(request.url)
  if (url.href === mark.href) {
    event.respondWith(fetch(request).catch(() => caches.match(mark.href, { cacheName })))
  } else if (request.mode === 'navigate' && url.origin === scope.origin && url.pathname === scope.pathname) {
    event.respondWith(fetch(request).catch(() => caches.match(offline.href, { cacheName })))
  }
})
