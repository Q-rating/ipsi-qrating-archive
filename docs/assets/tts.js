/* 글 듣기: 브라우저에 들어 있는 한국어 음성(Web Speech API)으로 읽는다.
   글 머리말에 tts: 원고.txt 를 쓰면 그 원고를, tts: true 면 본문 문장을 읽는다. */
(function () {
  var box = document.querySelector(".qr-tts");
  if (!box) return;
  var synth = window.speechSynthesis;
  if (!synth || typeof SpeechSynthesisUtterance === "undefined") {
    box.hidden = false;
    box.innerHTML = '<p class="qr-tts__note">이 브라우저에서는 듣기 기능을 쓸 수 없습니다. 크롬·사파리·삼성 인터넷에서 열어 주세요.</p>';
    return;
  }
  box.hidden = false;
  var play = box.querySelector(".qr-tts__play");
  var stop = box.querySelector(".qr-tts__stop");
  var rate = box.querySelector("select");
  var now = box.querySelector(".qr-tts__now");
  var parts = null, idx = 0, state = "idle"; // idle | playing | paused

  var chapters = []; // [{title, start, page}]  원고의 [3쪽] 제목 줄
  function split(text) {
    var out = [];
    text.split(/\n+/).forEach(function (line) {
      line = line.trim();
      if (!line) return;
      var m = line.match(/^\[(\d+)쪽\]\s*(.*)$/);
      if (m) {
        chapters.push({ page: +m[1], title: m[1] + "쪽 " + m[2], start: out.length });
        return;
      }
      // 크롬은 긴 문장을 중간에 끊으므로 문장 단위로 나눈다
      (line.match(/[^.!?。]+[.!?。]?/g) || [line]).forEach(function (s) {
        s = s.trim();
        if (s) out.push(s);
      });
    });
    return out;
  }
  function fromBody() {
    var root = document.querySelector(".md-content__inner");
    var text = [];
    root.querySelectorAll("h1, h2, h3, p, li").forEach(function (el) {
      if (el.closest(".cafe-related, .cafe-article__meta, .qr-tts, .qr-cta, table, .cafe-article__board, .md-source-file")) return;
      text.push(el.innerText);
    });
    return split(text.join("\n"));
  }
  function load() {
    if (parts) return Promise.resolve(parts);
    var src = box.getAttribute("data-src");
    if (!src) return Promise.resolve(parts = fromBody());
    return fetch(src).then(function (r) { return r.text(); })
      .then(function (t) { parts = split(t); buildChapters(); return parts; })
      .catch(function () { return (parts = fromBody()); });
  }
  var pick = null;
  function buildChapters() {
    if (!chapters.length || pick) return;
    pick = document.createElement("select");
    pick.className = "qr-tts__chapter";
    pick.setAttribute("aria-label", "들을 쪽 고르기");
    chapters.forEach(function (c, i) {
      var o = document.createElement("option");
      o.value = i; o.textContent = c.title;
      pick.appendChild(o);
    });
    box.insertBefore(pick, box.querySelector(".qr-tts__rate"));
    pick.addEventListener("change", function () {
      idx = chapters[+pick.value].start;
      var img = pageImg(chapters[+pick.value].page);
      if (img) img.scrollIntoView({ behavior: "smooth", block: "start" });
      state = "playing"; play.textContent = "❚❚ 일시정지"; stop.disabled = false; box.classList.add("is-playing");
      synth.cancel(); speak();
    });
  }
  function pageImg(n) {
    var imgs = document.querySelectorAll(".qr-pages img");
    return imgs[n - 1] || null;
  }
  function chapterAt(i) {
    var c = -1;
    chapters.forEach(function (ch, k) { if (ch.start <= i) c = k; });
    return c;
  }
  function mark() { // 지금 읽는 쪽의 이미지에 테두리
    document.querySelectorAll(".qr-pages img.is-reading").forEach(function (el) { el.classList.remove("is-reading"); });
    var c = chapterAt(idx);
    if (c < 0 || state === "idle") return;
    if (pick) pick.value = c;
    var img = pageImg(chapters[c].page);
    if (img) img.classList.add("is-reading");
  }
  function voice() {
    var vs = synth.getVoices().filter(function (v) { return /^ko/i.test(v.lang); });
    // 자연스러운 음성(Google·Natural·Yuna 등)을 먼저 고른다
    return vs.filter(function (v) { return /natural|google|yuna|online/i.test(v.name); })[0] || vs[0] || null;
  }
  function speak() {
    if (idx >= parts.length) return reset();
    var u = new SpeechSynthesisUtterance(parts[idx]);
    u.lang = "ko-KR";
    var v = voice();
    if (v) u.voice = v;
    u.rate = parseFloat(rate.value) || 1;
    u.onend = function () { if (state === "playing") { idx++; speak(); } };
    u.onerror = function (e) { if (e.error !== "interrupted" && e.error !== "canceled") reset(); };
    now.textContent = parts[idx];
    mark();
    synth.speak(u);
  }
  function reset() {
    synth.cancel();
    state = "idle"; idx = 0;
    play.textContent = "🔊 듣기"; stop.disabled = true; now.textContent = "";
    box.classList.remove("is-playing");
    mark();
  }
  play.addEventListener("click", function () {
    if (state === "playing") { // 일시정지
      state = "paused"; synth.cancel(); play.textContent = "▶ 이어 듣기"; box.classList.remove("is-playing");
      return;
    }
    load().then(function () {
      state = "playing"; play.textContent = "❚❚ 일시정지"; stop.disabled = false; box.classList.add("is-playing");
      synth.cancel(); speak();
    });
  });
  stop.addEventListener("click", reset);
  if (box.getAttribute("data-src")) load();
  rate.addEventListener("change", function () {
    if (state === "playing") { synth.cancel(); speak(); } // 지금 문장부터 새 속도로
  });
  window.addEventListener("pagehide", function () { synth.cancel(); });
  if (synth.onvoiceschanged !== undefined) synth.onvoiceschanged = function () {};
})();
