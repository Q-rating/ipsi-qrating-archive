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

  function split(text) {
    var out = [];
    text.split(/\n+/).forEach(function (line) {
      line = line.trim();
      if (!line) return;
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
      .then(function (t) { return (parts = split(t)); })
      .catch(function () { return (parts = fromBody()); });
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
    synth.speak(u);
  }
  function reset() {
    synth.cancel();
    state = "idle"; idx = 0;
    play.textContent = "🔊 듣기"; stop.disabled = true; now.textContent = "";
    box.classList.remove("is-playing");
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
  rate.addEventListener("change", function () {
    if (state === "playing") { synth.cancel(); speak(); } // 지금 문장부터 새 속도로
  });
  window.addEventListener("pagehide", function () { synth.cancel(); });
  if (synth.onvoiceschanged !== undefined) synth.onvoiceschanged = function () {};
})();
