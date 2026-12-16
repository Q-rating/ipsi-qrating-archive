// 홈 화면 앱(PWA)용 서비스 워커: 새 자료가 바로 보이도록 '인터넷 먼저', 끊기면 저장해 둔 화면을 보여 준다.
const CACHE = "qr-v1";
self.addEventListener("install", (e) => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  e.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok && !req.url.endsWith(".pdf") && !req.url.endsWith(".xlsx")) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
        }
        return res;
      })
      .catch(() => caches.match(req))
  );
});
