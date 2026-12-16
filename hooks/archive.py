"""입시Q레이팅 자료실 빌드 훅.

하는 일
1. 하위 메뉴 페이지(각 폴더의 index.md)에 `<!-- posts -->` 자리가 있으면,
   그 폴더의 글과 지정한 태그가 붙은 글을 최신순 목록으로 채운다.
2. 본문의 %%CONSULT_URL%% 를 mkdocs.yml 의 consult_url 로 바꾼다.
3. 홈(index.md)의 `<!-- recent -->` 자리에 사이트 전체 최신 글을 채운다.
4. 글 수가 `min_posts`(기본 1)보다 적은 하위 메뉴는 메뉴에서 숨긴다.
   하위 메뉴가 모두 숨겨진 상단 메뉴도 함께 숨긴다.
5. 홈의 `<!-- featured -->` 자리에 `featured: true` 글 중 가장 최근 1편을 큰 카드로 넣는다.
6. 홈의 `<!-- latest:폴더:개수 -->` 자리에 그 폴더(예: roadmap)의 최신 글을 넣는다.
7. 하위 메뉴 index.md 에 `corner: 코너명` 이 있으면, 그 폴더 글 맨 위에 코너 이름을 달고
   목록에도 [코너명]을 붙인다 (원장 칼럼 연재 코너용).
8. 상단 띠에 보여줄 최종 업데이트 날짜(config.extra.updated)를 정한다.
9. 카페형 화면용 값: 게시판별 글 수·새 글 표시(config.extra.cafe), 게시판 목록 표,
   글 위의 게시판 이름·작성자 줄, 글 위·아래 '이 게시판 최근 글' 5편 표와 목록 버튼.
   `listing: {all: true}` 인 페이지(모든 별 보기)는 모든 글을 보여준다.

글(post)은 docs 아래의 .md 중 index.md, about/, tags.md, all.md 를 뺀 모든 파일이다.
글 맨 위 정보(front matter)에서 title, date, tags, summary 를 읽는다.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import html
import logging
import os
import posixpath
import re

from mkdocs.structure.files import File
from mkdocs.structure.nav import Section
from mkdocs.utils import get_relative_url
from mkdocs.utils.meta import get_data

POSTS_MARK = "<!-- posts -->"
RECENT_MARK = "<!-- recent -->"
FEATURED_MARK = "<!-- featured -->"
YEARS_MARK = "<!-- years -->"
GRADES = ["고3", "고2", "고1", "중3"]  # 학년도 버튼 4개: 현 고3 ~ 현 중3
LATEST_RE = re.compile(r"<!-- latest:([\w\-/]+):(\d+) -->")

log = logging.getLogger("mkdocs.hooks.archive")

_posts: list[dict] = []
_index_meta: dict[str, dict] = {}
_boards: dict[str, dict] = {}  # 하위 메뉴 index.md -> {section, title}
NEW_DAYS = 7  # 이 기간 안에 올라온 글에 N 표시
RELATED_COUNT = 5  # 글 위·아래 게시판 목록에 보일 최근 글 수


def _is_post(src: str) -> bool:
    name = posixpath.basename(src)
    return (
        src.endswith(".md")
        and name != "index.md"
        and not src.startswith("about/")
        and src not in ("tags.md", "all.md")
    )


def _title_from(markdown: str, meta: dict, src: str) -> str:
    if meta.get("title"):
        return str(meta["title"])
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return posixpath.splitext(posixpath.basename(src))[0]


def on_files(files, config):
    _posts.clear()
    _index_meta.clear()
    for f in files:
        if not f.src_uri.endswith(".md"):
            continue
        with open(f.abs_src_path, encoding="utf-8-sig") as fh:
            raw = fh.read()
        markdown, meta = get_data(raw)
        if raw.lstrip().startswith("---") and not meta:
            # 맨 위 정보에 콜론(:) 등이 따옴표 없이 들어가면 날짜·태그가 모두 사라진다
            log.warning(
                "%s: 맨 위 정보(front matter)를 읽지 못했습니다. "
                "제목에 콜론(:)이 있으면 제목을 따옴표로 감싸 주세요.", f.src_uri
            )
        if posixpath.basename(f.src_uri) == "index.md":
            _index_meta[f.src_uri] = meta or {}
            continue
        if not _is_post(f.src_uri) or (meta or {}).get("draft"):
            continue
        tags = meta.get("tags") or []
        if isinstance(tags, str):
            tags = [tags]
        _posts.append(
            {
                "src": f.src_uri,
                "folder": posixpath.dirname(f.src_uri),
                "title": _title_from(markdown, meta, f.src_uri),
                "date": str(meta.get("date") or ""),
                "summary": str(meta.get("summary") or ""),
                "tags": [str(t) for t in tags],
                "featured": bool(meta.get("featured")),
            }
        )
    _posts.sort(key=lambda p: p["date"], reverse=True)
    for p in _posts:
        p["corner"] = _corner_of(p["folder"])
    today = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).date()
    config.extra["updated"] = today.isoformat().replace("-", ".")
    # 학년도 목록 페이지(year/2028/ 등)를 자동으로 만든다.
    # 올해 학기 기준 현 고3 ~ 현 중3 + 다음 해 중3까지(3월 전 마지막 빌드에서도 새 학년도 페이지가 있도록),
    # 그리고 글에 붙은 학년도 태그는 모두.
    s = _school_year(today)
    years = set(range(s + 1, s + 6))
    for p in _posts:
        for t in p["tags"]:
            m = re.fullmatch(r"(\d{4})학년도", t)
            if m:
                years.add(int(m.group(1)))
    for y in sorted(years):
        src = f"year/{y}/index.md"
        if files.get_file_from_path(src):
            continue
        body = (
            f"---\ntitle: {y}학년도\nlisting:\n  tag: {y}학년도\n---\n\n# {y}학년도\n\n"
            f"{y}학년도 입시에 해당하는 글을 메뉴와 상관없이 모았습니다.\n\n{POSTS_MARK}\n"
        )
        files.append(File.generated(config, src, content=body))
        _index_meta[src] = {"title": f"{y}학년도", "listing": {"tag": f"{y}학년도"}}
    return files


def _school_year(d) -> int:
    """학교 학년은 3월에 바뀐다. 2026년 3월~2027년 2월은 2026 학기."""
    return d.year if d.month >= 3 else d.year - 1


def _years_buttons(page_url: str) -> str:
    """홈 학년도 버튼. 빌드 날짜 기준으로 그려 두고, assets/years.js 가 방문 날짜 기준으로 다시 맞춘다."""
    today = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).date()
    s = _school_year(today)
    out = []
    for y in range(s + 1, s + 6):  # 마지막 1개는 3월이 지나면 보이도록 숨겨 둔다
        k = y - s - 1
        label = GRADES[k] if k < len(GRADES) else ""
        hidden = "" if label else " hidden"
        rel = get_relative_url(f"year/{y}/", page_url)
        out.append(
            f'<a class="qr-pill" data-year="{y}" href="{rel}"{hidden}>{y}학년도 <small>현 {label}</small></a>'
        )
    return '<p class="qr-years">' + "".join(out) + "</p>"


def _corner_of(folder: str) -> str:
    while folder:
        meta = _index_meta.get(folder + "/index.md") or {}
        if meta.get("corner"):
            return str(meta["corner"])
        folder = posixpath.dirname(folder)
    return ""


def _listing(meta: dict) -> dict | None:
    listing = meta.get("listing")
    return listing if isinstance(listing, dict) else None


def _posts_for(listing: dict) -> list[dict]:
    if listing.get("all"):
        return list(_posts)
    folder = str(listing.get("folder", "")).strip("/")
    tag = listing.get("tag")
    tags = [str(t) for t in (tag if isinstance(tag, list) else [tag] if tag else [])]
    picked = []
    for p in _posts:
        in_folder = folder and (p["folder"] == folder or p["folder"].startswith(folder + "/"))
        tagged = any(t in p["tags"] for t in tags)
        if in_folder or tagged:
            picked.append(p)
    return picked


def _visible(src: str) -> bool:
    meta = _index_meta.get(src)
    listing = _listing(meta or {})
    if listing is None:
        return True
    # 글이 없는 게시판도 메뉴에 보인다(사용자 지침 2026-12-16). 숨기려면 index.md 에 min_posts: 1
    need = int((meta or {}).get("min_posts", 0))
    return len(_posts_for(listing)) >= need


def _prune(items):
    kept = []
    for item in items:
        if isinstance(item, Section):
            item.children = _prune(item.children)
            if item.children:
                kept.append(item)
        elif getattr(item, "file", None) is not None:
            if _visible(item.file.src_uri):
                kept.append(item)
        else:
            kept.append(item)
    return kept


def on_nav(nav, config, files):
    nav.items = _prune(nav.items)
    visible = set()

    def walk(items):
        for i in items:
            if isinstance(i, Section):
                walk(i.children)
            elif getattr(i, "file", None) is not None:
                visible.add(i.file.src_uri)

    walk(nav.items)
    _boards.clear()
    counts, new = {}, {}
    for sec in nav.items:
        if not isinstance(sec, Section):
            # 하위 메뉴 없이 바로 게시판인 상단 메뉴 (예: Q의 별 노트)
            f = getattr(sec, "file", None)
            if f is not None and f.src_uri != "index.md":
                src = f.src_uri
                _boards[src] = {"section": None, "title": sec.title}
                listing = _listing(_index_meta.get(src) or {})
                posts = _posts_for(listing) if listing else []
                counts[src] = len(posts)
                new[src] = any(_is_new(p) for p in posts)
            continue
        for c in sec.children:
            if getattr(c, "file", None) is None:
                continue
            src = c.file.src_uri
            _boards[src] = {"section": sec.title, "title": c.title}
            listing = _listing(_index_meta.get(src) or {})
            posts = _posts_for(listing) if listing else []
            counts[src] = len(posts)
            new[src] = any(_is_new(p) for p in posts)
    config.extra["cafe"] = {
        "total": len(_posts),
        "counts": counts,
        "new": new,
        "any_new": any(_is_new(p) for p in _posts),
    }
    pages = [p for p in nav.pages if p.file.src_uri in visible]
    for i, p in enumerate(pages):
        p.previous_page = pages[i - 1] if i > 0 else None
        p.next_page = pages[i + 1] if i + 1 < len(pages) else None
    nav.pages = pages
    return nav


def _is_new(p: dict) -> bool:
    try:
        d = _dt.date.fromisoformat(p["date"])
    except ValueError:
        return False
    today = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).date()
    return (today - d).days < NEW_DAYS


def _dot(date: str) -> str:
    return date.replace("-", ".") + "." if date else ""


def _href(src: str, page, files) -> str:
    f = files.get_file_from_path(src)
    if f is None:
        return src
    return get_relative_url(f.url, page.url) or "./"


def _render(posts: list[dict], page, files, config, empty: str, current: str = "") -> str:
    """네이버 카페 게시판처럼 번호 · 제목 · 작성자 · 작성일 표를 만든다."""
    if not posts:
        return f'<p class="qr-empty">{empty}</p>'
    writer = html.escape(str(config.extra.get("cafe_manager", "입시Q레이팅")))
    rows = []
    order = {q["src"]: len(_posts) - k for k, q in enumerate(_posts)}  # 카페처럼 사이트 전체 글 번호
    for p in posts:
        head = p.get("corner") or (p["tags"][0] if p["tags"] else "")
        head_html = f'<span class="cafe-board__head">[{html.escape(head)}]</span> ' if head else ""
        new_html = ' <span class="cafe-new" title="새 글">N</span>' if _is_new(p) else ""
        summary = (
            f'<span class="cafe-board__summary">{html.escape(p["summary"])}</span>'
            if p["summary"] else ""
        )
        cls = ' class="is-current"' if p["src"] == current else ""
        rows.append(
            f'<tr{cls}><td class="cafe-board__no">{order.get(p["src"], "")}</td>'
            f'<td class="cafe-board__subj">{head_html}'
            f'<a href="{_href(p["src"], page, files)}">{html.escape(p["title"])}</a>{new_html}{summary}</td>'
            f'<td class="cafe-board__writer">{writer}</td>'
            f'<td class="cafe-board__date">{_dot(p["date"])}</td></tr>'
        )
    return (
        '\n<table class="cafe-board">'
        '<colgroup><col class="c-no"><col><col class="c-writer"><col class="c-date"></colgroup>'
        '<thead><tr><th class="cafe-board__no">번호</th><th>제목</th>'
        '<th class="cafe-board__writer">작성자</th><th class="cafe-board__date">작성일</th></tr></thead>'
        "<tbody>" + "".join(rows) + "</tbody></table>\n"
    )


def _board_of(src: str) -> str | None:
    folder = posixpath.dirname(src)
    while folder:
        idx = folder + "/index.md"
        if idx in _index_meta:
            return idx
        folder = posixpath.dirname(folder)
    return None


def _article(markdown: str, page, files, config) -> str:
    """글 위에 게시판 이름과 작성자 줄, 글 아래에 같은 게시판의 다른 글을 붙인다."""
    src = page.file.src_uri
    me = next((p for p in _posts if p["src"] == src), None)
    board = _board_of(src)
    info = _boards.get(board or "")
    board_title = (info or {}).get("title") or (_index_meta.get(board or "") or {}).get("title", "")
    crumb = ""
    if board:
        sec = (info or {}).get("section")
        label = f"{html.escape(sec)} › {html.escape(str(board_title))}" if sec else html.escape(str(board_title))
        crumb = f'<p class="cafe-article__board"><a href="{_href(board, page, files)}">{label} ›</a></p>\n\n'
    writer = html.escape(str(config.extra.get("cafe_manager", "입시Q레이팅")))
    date = _dot(me["date"]) if me else ""
    meta = (
        '\n\n<div class="cafe-article__meta"><span class="cafe-avatar" aria-hidden="true">Q</span>'
        f'<div><p class="cafe-article__writer"><strong>{writer}</strong> <span class="cafe-badge">매니저</span></p>'
        f'<p class="cafe-article__date">{date}</p></div></div>\n\n'
    )
    tts = page.meta.get("tts")
    if tts:
        # 듣기 버튼: tts 에 원고(.txt) 경로를 주면 그 원고를, true 면 본문을 읽는다 (assets/tts.js)
        script = ""
        if isinstance(tts, str):
            script = f' data-src="{html.escape(_href(posixpath.normpath(posixpath.join(posixpath.dirname(src), tts)), page, files))}"'
        meta = meta.rstrip("\n") + (
            f'\n\n<div class="qr-tts"{script} hidden>'
            '<button type="button" class="qr-tts__play" aria-label="글 듣기">🔊 듣기</button>'
            '<button type="button" class="qr-tts__stop" aria-label="그만 듣기" disabled>■ 정지</button>'
            '<label class="qr-tts__rate">속도 <select aria-label="읽기 속도">'
            '<option value="0.8">0.8배</option><option value="1" selected>1배</option>'
            '<option value="1.2">1.2배</option><option value="1.5">1.5배</option></select></label>'
            '<p class="qr-tts__now" aria-live="polite"></p></div>\n\n'
        )
    lines = markdown.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("# "):
            lines.insert(i + 1, meta)
            break
    else:
        lines.insert(0, meta)
    body = "\n".join(lines)
    related = ""
    if board:
        listing = _listing(_index_meta.get(board) or {}) or {"folder": posixpath.dirname(board)}
        recent = _posts_for(listing)[:RELATED_COUNT]  # 같은 게시판 최근 글
        board_href = _href(board, page, files)
        related = (
            f'<div class="cafe-related"><div class="cafe-related__bar"><p class="cafe-related__title">'
            f'<strong>{html.escape(str(board_title))}</strong> 게시판 최근 글</p>'
            f'<a class="cafe-btn cafe-related__list" href="{board_href}">목록</a></div>'
            + _render(recent, page, files, config, "", current=src)
            + "</div>"
        )
    # 글 위: 게시판 경로 → 제목·작성자 / 글 아래: 같은 게시판 최근 글
    # 글 위 목록은 빼고(사용자 지시 2026-12-17), 오른쪽 아래 '상담 신청' 위에 떠 있는 '목록' 버튼을 둔다.
    bottom = f'\n\n<div class="cafe-related--bottom">{related}</div>\n' if related else ""
    fab = (
        f'\n\n<a class="qr-fab qr-fab--list" href="{_href(board, page, files)}" '
        f'aria-label="{html.escape(str(board_title))} 목록으로">☰ 목록</a>\n'
    ) if board else ""
    markdown = crumb + body + bottom + fab
    return markdown


def _featured(here: str) -> str:
    picks = [p for p in _posts if p["featured"]]
    if not picks:
        return ""
    p = picks[0]
    rel = posixpath.relpath(p["src"], posixpath.dirname(here) or ".")
    label = p["corner"] or "추천 자료"
    info = " · ".join([x for x in [p["date"], " · ".join(p["tags"])] if x])
    return (
        '<div class="qr-featured" markdown>\n'
        f'<p class="qr-featured__label">{label}</p>\n'
        f'<p class="qr-featured__title" markdown>[{p["title"]}]({rel})</p>\n'
        + (f'<p class="qr-featured__summary">{p["summary"]}</p>\n' if p["summary"] else "")
        + (f'<p class="qr-meta">{info}</p>\n' if info else "")
        + f'\n[자세히 보기]({rel}){{ .md-button .md-button--primary }}\n'
        "</div>"
    )


def _latest(folder: str, n: int, here: str) -> str:
    folder = folder.strip("/")
    # 그 메뉴 폴더에 실제로 올린 글만 (글은 한 메뉴에만 올라가며, 다른 메뉴 목록에 겹쳐 나오지 않는다)
    srcs = {p["src"] for p in _posts if p["folder"] == folder or p["folder"].startswith(folder + "/")}
    picked = [p for p in _posts if p["src"] in srcs][:n]
    if not picked:
        return '<p class="qr-empty">곧 첫 자료가 올라옵니다.</p>'
    base = posixpath.dirname(here) or "."
    lines = []
    for p in picked:
        rel = posixpath.relpath(p["src"], base)
        new = ' <span class="cafe-new">N</span>' if _is_new(p) else ""
        lines.append(f"- [{p['title']}]({rel}){new} <span class=\"qr-meta\">{_dot(p['date'])}</span>")
    return "\n".join(lines)


def on_page_markdown(markdown, page, config, files):
    src = page.file.src_uri
    markdown = markdown.replace("%%CONSULT_URL%%", str(config.extra.get("consult_url", "")))
    if POSTS_MARK in markdown:
        listing = _listing(page.meta) or {"folder": posixpath.dirname(src)}
        markdown = markdown.replace(
            POSTS_MARK,
            _render(_posts_for(listing), page, files, config, "아직 올라온 자료가 없습니다."),
        )
    if YEARS_MARK in markdown:
        markdown = markdown.replace(YEARS_MARK, _years_buttons(page.url))
    if FEATURED_MARK in markdown:
        markdown = markdown.replace(FEATURED_MARK, _featured(src))
    markdown = LATEST_RE.sub(lambda m: _latest(m.group(1), int(m.group(2)), src), markdown)
    if _is_post(src):
        markdown = _article(markdown, page, files, config)
    if RECENT_MARK in markdown:
        n = int(config.extra.get("recent_count", 7))
        markdown = markdown.replace(
            RECENT_MARK, _render(_posts[:n], page, files, config, "곧 첫 자료가 올라옵니다.")
        )
    return markdown


_ASSET_RE = re.compile(r'((?:href|src)="[^"]*assets/(?:extra|theme|cafe)\.css|(?:href|src)="[^"]*assets/(?:tts|years)\.js)"')
_asset_ver: dict[str, str] = {}


def _ver(config) -> str:
    """CSS·JS 내용으로 만든 짧은 버전값. 파일이 바뀌면 주소가 바뀌어 브라우저가 옛 파일을 쓰지 않는다."""
    if "v" not in _asset_ver:
        h = hashlib.md5()
        for name in ("extra.css", "theme.css", "cafe.css", "tts.js", "years.js"):
            path = os.path.join(config["docs_dir"], "assets", name)
            if os.path.exists(path):
                with open(path, "rb") as fh:
                    h.update(fh.read())
        _asset_ver["v"] = h.hexdigest()[:8]
    return _asset_ver["v"]


def on_pre_build(config):
    _asset_ver.clear()


def on_post_page(output, page, config):
    v = _ver(config)
    return _ASSET_RE.sub(lambda m: f'{m.group(1)}?v={v}"', output)
