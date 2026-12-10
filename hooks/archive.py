"""입시Q레이팅 자료실 빌드 훅.

하는 일
1. 하위 메뉴 페이지(각 폴더의 index.md)에 `<!-- posts -->` 자리가 있으면,
   그 폴더의 글과 지정한 태그가 붙은 글을 최신순 목록으로 채운다.
2. 본문의 %%CONSULT_URL%% 를 mkdocs.yml 의 consult_url 로 바꾼다.
3. 홈(index.md)의 `<!-- recent -->` 자리에 사이트 전체 최신 글을 채운다.
4. 글 수가 `min_posts`(기본 1)보다 적은 하위 메뉴는 메뉴에서 숨긴다.
   하위 메뉴가 모두 숨겨진 상단 메뉴도 함께 숨긴다.

글(post)은 docs 아래의 .md 중 index.md, about/, tags.md 를 뺀 모든 파일이다.
글 맨 위 정보(front matter)에서 title, date, tags, summary 를 읽는다.
"""

from __future__ import annotations

import os
import posixpath

from mkdocs.structure.nav import Section
from mkdocs.utils.meta import get_data

POSTS_MARK = "<!-- posts -->"
RECENT_MARK = "<!-- recent -->"

_posts: list[dict] = []
_index_meta: dict[str, dict] = {}


def _is_post(src: str) -> bool:
    name = posixpath.basename(src)
    return (
        src.endswith(".md")
        and name != "index.md"
        and not src.startswith("about/")
        and src != "tags.md"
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
            markdown, meta = get_data(fh.read())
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
            }
        )
    _posts.sort(key=lambda p: p["date"], reverse=True)
    return files


def _listing(meta: dict) -> dict | None:
    listing = meta.get("listing")
    return listing if isinstance(listing, dict) else None


def _posts_for(listing: dict) -> list[dict]:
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
    need = int((meta or {}).get("min_posts", 1))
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
    pages = [p for p in nav.pages if p.file.src_uri in visible]
    for i, p in enumerate(pages):
        p.previous_page = pages[i - 1] if i > 0 else None
        p.next_page = pages[i + 1] if i + 1 < len(pages) else None
    nav.pages = pages
    return nav


def _render(posts: list[dict], here: str, empty: str) -> str:
    if not posts:
        return f'<p class="qr-empty">{empty}</p>'
    base = posixpath.dirname(here)
    lines = []
    for p in posts:
        rel = posixpath.relpath(p["src"], base or ".")
        info = " · ".join([x for x in [p["date"], " · ".join(p["tags"])] if x])
        line = f"- [{p['title']}]({rel})"
        if info:
            line += f' <span class="qr-meta">{info}</span>'
        if p["summary"]:
            line += f"  \n  {p['summary']}"
        lines.append(line)
    return "\n".join(lines)


def on_page_markdown(markdown, page, config, files):
    src = page.file.src_uri
    markdown = markdown.replace("%%CONSULT_URL%%", str(config.extra.get("consult_url", "")))
    if POSTS_MARK in markdown:
        listing = _listing(page.meta) or {"folder": posixpath.dirname(src)}
        markdown = markdown.replace(
            POSTS_MARK, _render(_posts_for(listing), src, "아직 올라온 자료가 없습니다.")
        )
    if RECENT_MARK in markdown:
        n = int(config.extra.get("recent_count", 8))
        markdown = markdown.replace(
            RECENT_MARK, _render(_posts[:n], src, "곧 첫 자료가 올라옵니다.")
        )
    return markdown
