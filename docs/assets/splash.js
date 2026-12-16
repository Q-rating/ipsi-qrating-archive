// 홈 화면 앱 시작 화면: 앱(홈 화면에서 연 경우)에서만, 앱을 열 때 한 번 보여 준다.
// 브라우저에서 미리 보려면 주소 끝에 ?splash=1
(function () {
  var force = /[?&]splash=1/.test(location.search);
  var app = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  if (!force && (!app || sessionStorage.getItem("qrSplash"))) return;
  sessionStorage.setItem("qrSplash", "1");

  var base = document.currentScript.src.replace(/assets\/splash\.js.*$/, "");
  var text = "대학의시선을담아너희별찾라!별자리지도별빛서가Q의별노트";
  var font = document.createElement("link");
  font.rel = "stylesheet";
  font.href = "https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@400;700&display=swap&text=" + encodeURIComponent(text);
  document.head.appendChild(font);

  var menus = [
    ["✦", "별자리 지도", "대입 전형 분석", "analysis/plan/"],
    ["❖", "별빛 서가", "대학·모의고사 자료실", "library/univ/"],
    ["✎", "Q의 별 노트", "칼럼", "column/"]
  ];
  var el = document.createElement("div");
  el.className = "qr-splash";
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-label", "입시Q레이팅 시작 화면");
  el.innerHTML =
    '<div class="qr-splash__ring"></div>' +
    '<div class="qr-splash__c">' +
    '<img class="qr-splash__logo" src="' + base + 'assets/logo-white.svg" alt="Q Rating">' +
    '<p class="qr-splash__sub">대학의 시선을 담아</p>' +
    '<h1 class="qr-splash__title">너희의 별을<br>찾아라!!!</h1>' +
    '<nav class="qr-splash__menu">' +
    menus.map(function (m) {
      return '<a href="' + base + m[3] + '"><b>' + m[0] + '</b><span><strong>' + m[1] + '</strong><em>' + m[2] + "</em></span></a>";
    }).join("") +
    "</nav></div>" +
    '<p class="qr-splash__foot">입시Q레이팅</p>';
  document.documentElement.appendChild(el);

  function close() {
    if (!el.parentNode) return;
    el.classList.add("is-out");
    setTimeout(function () { el.remove(); }, 450);
  }
  el.addEventListener("click", function (e) { if (!e.target.closest("a")) close(); });
  setTimeout(close, force ? 60000 : 2200);
})();
