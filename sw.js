// 離線存檔：第一次連網打開時把整個遊戲存在手機，之後不連網也能開。
// 改了遊戲內容就把版本號加一，手機下次連網時會自動換新。
const VERSION = 'fangsong-v31';
const FILES = ['./', './index.html', './manifest.webmanifest', './icon-180.png', './icon-512.png','./snd/paper.mp3','./snd/pour.mp3','./snd/laugh.mp3','./snd/a_rain.mp3','./snd/a_window.mp3','./snd/a_waves.mp3','./snd/a_river.mp3','./snd/a_fire.mp3','./snd/a_birds.mp3','./snd/a_crickets.mp3','./snd/a_leaves.mp3','./snd/a_chimes.mp3'];

// 下載時在網址後面加上版本號，避免拿到中途暫存的舊檔；主頁還要確認真的是這一版，不是就當作沒下載成功，下次再試。
self.addEventListener('install', (e) => {
  const n = VERSION.split('-v')[1];
  e.waitUntil(caches.open(VERSION).then((c) => Promise.all(FILES.map(async (f) => {
    const r = await fetch(f + '?v=' + n + '_' + Date.now(), { cache: 'no-store' });
    if (!r.ok) throw new Error('下載失敗 ' + f);
    if (f === './' || f === './index.html') { const s = await r.clone().text(); if (!s.includes("const VER='第 " + n + " 版'")) throw new Error('拿到舊檔 ' + f); }
    await c.put(f, r);
  }))).then(() => self.skipWaiting()));
});

// 頁面來問「該存幾個檔、實際存了幾個」，用來發現存檔被手機清掉的情況。
self.addEventListener('message', (e) => {
  if (e.data === 'check' && e.ports && e.ports[0]) {
    e.waitUntil(caches.open(VERSION).then((c) => c.keys()).then((k) => e.ports[0].postMessage({ need: FILES.length, have: k.length, ver: VERSION })));
  }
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
