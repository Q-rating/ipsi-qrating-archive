/* 홈 학년도 버튼: 방문한 날짜 기준으로 '현 고3 ~ 현 중3' 4개를 보여 준다.
   학교 학년은 3월에 바뀐다(2027년 3월부터 2028학년도가 현 고3). */
(function () {
  var box = document.querySelector(".qr-years");
  if (!box) return;
  var grades = ["고3", "고2", "고1", "중3"];
  // 한국 시간 기준 날짜
  var now = new Date(Date.now() + 9 * 3600 * 1000);
  var y = now.getUTCFullYear(), m = now.getUTCMonth() + 1;
  var school = m >= 3 ? y : y - 1;
  box.querySelectorAll("a[data-year]").forEach(function (a) {
    var k = +a.getAttribute("data-year") - school - 1;
    var label = grades[k];
    a.hidden = !label;
    var small = a.querySelector("small");
    if (label && small) small.textContent = "현 " + label;
  });
})();
