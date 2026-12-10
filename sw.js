// 離線存檔：第一次連網打開時把整個遊戲存在手機，之後不連網也能開。
// 改了遊戲內容就把版本號加一，手機下次連網時會自動換新。
const VERSION = 'fangsong-v24';
const FILES = ['./', './index.html', './manifest.webmanifest', './icon-180.png', './icon-512.png','./snd/paper.mp3','./snd/pour.mp3','./snd/laugh.mp3','./snd/a_rain.mp3','./snd/a_window.mp3','./snd/a_waves.mp3','./snd/a_river.mp3','./snd/a_fire.mp3','./snd/a_birds.mp3','./snd/a_crickets.mp3','./snd/a_leaves.mp3','./snd/a_chimes.mp3'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true }).then((hit) => {
      if (hit) return hit;
      return fetch(e.request).catch(() =>
        e.request.mode === 'navigate' ? caches.match('./index.html') : Response.error()
      );
    })
  );
});
