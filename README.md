# 입시Q레이팅 입시자료실 — 발행 설명서

이 저장소에 글 파일(.md)을 올리면 몇 분 안에 자료실 사이트가 자동으로 갱신됩니다. 코딩은 필요 없고 GitHub 웹 화면만 쓰면 됩니다.

## 1. 글 1편 올리기 (약 1시간)

1. `templates/` 폴더에서 맞는 템플릿을 엽니다.
   - `roadmap.md` 학년별 로드맵 · `guide.md` 전형 가이드 · `data.md` 일정·자료 · `column.md` 원장 칼럼
2. 템플릿 내용을 전부 복사합니다 (오른쪽 위 복사 버튼).
3. 아래 표에서 글을 둘 폴더로 들어가 **Add file → Create new file**을 누릅니다.
4. 파일 이름을 `날짜-영문제목.md` 형식으로 적습니다. 예: `2027-01-08-jeongsi-gunbyeol.md`
5. 복사한 템플릿을 붙여 넣고, 맨 위 정보(제목, 날짜, 태그, 요약)와 본문을 고쳐 씁니다.
6. **Commit changes**를 누릅니다.
7. 저장소 위쪽 **Actions** 탭에서 초록색 체크가 뜨면 사이트에 반영된 것입니다 (2~5분).

| 메뉴 | 하위 메뉴 | 폴더 |
| --- | --- | --- |
| 학년별 로드맵 | 예비고1·고1 / 고2 / 고3 | `docs/roadmap/grade-1` / `grade-2` / `grade-3` |
| 전형 가이드 | 학생부종합 / 학생부교과 / 논술·정시 | `docs/guide/hakjong` / `gyogwa` / `nonsul-jeongsi` |
| 일정·자료 | 연간 입시 일정표 / 대학별 요강 요약 / 입결 자료 | `docs/data/schedule` / `yogang` / `ipgyeol` |
| 원장 칼럼 | 월간 입시 변화 정리 / 전략 칼럼 / 합격 사례 | `docs/column/monthly` / `strategy` / `cases` |

PDF는 글과 같은 폴더에 **Add file → Upload files**로 올리고, 본문에서 `[요약표 PDF](파일이름.pdf)`처럼 연결합니다.

## 2. 맨 위 정보 규칙

```yaml
---
title: 고2 세특 기록 방향 잡는 법
date: 2027-01-08
tags: [고2, 학종]
summary: 한 줄 요약 (목록과 검색 결과에 보입니다)
---
```

- **tags**: 학년 1개 이상(`예비고1`, `고1`, `고2`, `고3`) + 전형 1개 이상(`학종`, `교과`, `논술`, `정시`, `공통`). 예비고1 글에는 `고1`도 같이 붙입니다.
- 태그를 붙이면 다른 메뉴에도 자동으로 보입니다. 예: 원장 칼럼에 `고2, 학종` 태그를 붙이면 '고2' 로드맵과 '학생부종합' 가이드 목록에도 나옵니다.
- 아직 공개하지 않을 글은 맨 위 정보에 `draft: true`를 넣으면 목록에서 빠집니다. (주소를 아는 사람은 볼 수 있으니 민감한 내용은 올리지 마세요.)
- 홈의 '새 자료', 각 하위 메뉴의 글 목록은 날짜 순으로 자동으로 만들어집니다. 메뉴 설정은 고칠 필요가 없습니다.
- 글이 하나도 없는 하위 메뉴는 메뉴에서 자동으로 숨겨지고, 첫 글이 올라가면 나타납니다. 합격 사례는 3편이 모여야 나타납니다.

## 3. 올리기 전 확인 (저장소는 공개입니다)

- [ ] 뉴스 기사 전문을 붙이지 않았다 (요약·해설·원문 링크만).
- [ ] 사교육 기관 설명회 자료·유료 배치표를 올리지 않았다.
- [ ] 대학·대교협 등 공개 자료는 출처와 링크를 적었다.
- [ ] 합격 사례는 동의를 받았고 이름·학교·성적표를 가렸다. 한 번 올린 파일은 지워도 수정 이력에 남습니다.
- [ ] 연락처 등 개인정보가 없다.
- [ ] 결제·가격 안내, "합격 보장" 같은 표현이 없다.

## 4. 운영자가 바꾸는 설정

`mkdocs.yml` 파일의 `extra:` 부분만 고치면 됩니다.

```yaml
extra:
  consult_url: "https://form.naver.com/..."   # 상담 신청 폼 주소
  band_url: "https://www.band.us/band/..."    # 네이버 밴드 (없으면 "")
  kakao_url: "https://pf.kakao.com/..."       # 카카오톡 채널 (없으면 "")
  blog_url: "https://blog.naver.com/..."      # 네이버 블로그
  recent_count: 8                              # 홈 '새 자료' 글 수
```

원장 소개와 컨설팅 프로그램 내용은 `docs/about/director.md`, `docs/about/program.md`에서 고칩니다.

## 5. 기술 메모

- 사이트 도구: MkDocs + Material for MkDocs, 배포: GitHub Actions → GitHub Pages (`.github/workflows/deploy.yml`)
- 목록 자동 생성·빈 메뉴 숨김: `hooks/archive.py`
- 디자인(시안 B, 색·카드·첫 화면): `docs/assets/theme.css`, 첫 화면 문구: `docs/index.md`
- 상담 띠·떠 있는 상담 버튼·본문 아래 상담 안내: `overrides/main.html`, 푸터: `overrides/partials/copyright.html`
- 한글 검색: `mkdocs.yml`의 `search: lang: [ko, en]`
- Material for MkDocs는 2027년 5월 5일 지원 종료 예정이며, 같은 팀의 후속 도구(Zensical)가 기존 `mkdocs.yml`과 호환됩니다. 2027년 상반기에 전환을 검토합니다.
