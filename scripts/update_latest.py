#!/usr/bin/env python3
"""홈페이지 '최신 영상·블로그 글' 영역을 새로 만든다.

유튜브(안낼세금) RSS와 네이버 블로그(dallanttax) RSS를 읽어
index.html 안의 <!-- LATEST:START --> ~ <!-- LATEST:END --> 사이를 바꾼다.
블로그 썸네일은 네이버가 외부 사이트 표시를 막을 수 있어 img/latest/ 에 내려받아 쓴다.
GitHub Actions(.github/workflows/latest.yml)가 3시간마다 실행한다.
"""
import datetime as dt
import email.utils
import html
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
IMG_DIR = os.path.join(ROOT, "img", "latest")

YT_CHANNEL_ID = "UCnbEZv6ihEmJuLdnInGvC-Q"  # 유튜브 @안낼세금
YT_FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={YT_CHANNEL_ID}"
BLOG_ID = "dallanttax"
BLOG_FEED = f"https://rss.blog.naver.com/{BLOG_ID}.xml"
COUNT = 3
KST = dt.timezone(dt.timedelta(hours=9))
UA = "Mozilla/5.0 (compatible; dalanttax-homepage-updater)"

START, END = "<!-- LATEST:START -->", "<!-- LATEST:END -->"


def get(url, referer=None, method="GET", follow=True):
    headers = {"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers, method=method)
    if follow:
        opener = urllib.request.build_opener()
    else:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=20) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


def is_short(video_id):
    """/shorts/ID 가 200이면 쇼츠, 다른 곳으로 넘기면 일반 영상."""
    try:
        status, _ = get(f"https://www.youtube.com/shorts/{video_id}", method="HEAD", follow=False)
        return status == 200
    except Exception:
        return False


def youtube_items():
    status, body = get(YT_FEED)
    if status != 200:
        raise RuntimeError(f"YouTube RSS {status}")
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    items = []
    for e in ET.fromstring(body).findall("a:entry", ns):
        vid = e.findtext("yt:videoId", namespaces=ns)
        if not vid or is_short(vid):
            continue  # 홈페이지에는 일반(가로) 영상만
        published = dt.datetime.fromisoformat(e.findtext("a:published", namespaces=ns))
        items.append({
            "title": e.findtext("a:title", namespaces=ns).strip(),
            "url": f"https://www.youtube.com/watch?v={vid}",
            "img": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            "date": published.astimezone(KST),
        })
        if len(items) == COUNT:
            break
    return items


def blog_items():
    status, body = get(BLOG_FEED)
    if status != 200:
        raise RuntimeError(f"Naver RSS {status}")
    items = []
    for it in ET.fromstring(body).iter("item"):
        link = (it.findtext("link") or "").strip()
        m = re.search(r"/(\d{9,})", link)
        if not m:
            continue
        log_no = m.group(1)
        desc = it.findtext("description") or ""
        img = re.search(r"<img[^>]+src=[\"']([^\"']+)", desc)
        summary = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", desc))).strip()
        summary = re.sub(r"^안녕하세요[^.!?]{0,40}입니다[.!]?\s*", "", summary)  # 매번 같은 인사말은 빼기
        items.append({
            "title": html.unescape((it.findtext("title") or "").strip()),
            "url": f"https://blog.naver.com/{BLOG_ID}/{log_no}",
            "log_no": log_no,
            "src": html.unescape(img.group(1)) if img else None,
            "summary": summary[:70] + ("…" if len(summary) > 70 else ""),
            "date": email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST),
        })
        if len(items) == COUNT:
            break
    os.makedirs(IMG_DIR, exist_ok=True)
    keep = set()
    for item in items:
        item["img"] = None
        if not item["src"]:
            continue
        name = f"blog-{item['log_no']}.jpg"
        path = os.path.join(IMG_DIR, name)
        if not os.path.exists(path):
            src = re.sub(r"\?type=\w+$", "", item["src"]) + "?type=w800"
            try:
                status, data = get(src, referer="https://blog.naver.com/")
                if status != 200 or len(data) < 1000:
                    status, data = get(item["src"], referer="https://blog.naver.com/")
                if status == 200 and len(data) >= 1000:
                    with open(path, "wb") as f:
                        f.write(data)
            except Exception as ex:
                print("thumbnail failed", item["url"], ex, file=sys.stderr)
        if os.path.exists(path):
            item["img"] = f"/img/latest/{name}"
            keep.add(name)
    for name in os.listdir(IMG_DIR):  # 지난 썸네일 정리
        if name.startswith("blog-") and name not in keep:
            os.remove(os.path.join(IMG_DIR, name))
    return items


def card(item, kind):
    e = html.escape
    date = item["date"].strftime("%Y.%m.%d")
    if item.get("img"):
        thumb = f'<img src="{e(item["img"])}" alt="" loading="lazy" width="480" height="270">'
    else:
        thumb = f'<span class="noimg">{e(item["title"])}</span>'
    extra = f'<p>{e(item["summary"])}</p>' if kind == "blog" and item.get("summary") else ""
    return (f'    <a class="card {kind}" href="{e(item["url"])}" target="_blank" rel="noopener">'
            f'<span class="thumb">{thumb}</span>'
            f'<span class="txt"><time datetime="{item["date"].date().isoformat()}">{date}</time>'
            f'<b>{e(item["title"])}</b>{extra}</span></a>')


def column(title, more_label, more_url, kind, items):
    cards = "\n".join(card(i, kind) for i in items)
    return (f'  <div class="feed {kind}">\n'
            f'   <div class="feed-head"><h3>{title}</h3>'
            f'<a href="{more_url}" target="_blank" rel="noopener">{more_label} →</a></div>\n'
            f'   <div class="cards">\n{cards}\n   </div>\n  </div>')


def main():
    with open(INDEX, encoding="utf-8") as f:
        page = f.read()
    if START not in page or END not in page:
        sys.exit("index.html 에 LATEST 표시가 없습니다")
    old = page[page.index(START) + len(START):page.index(END)]

    parts = []
    for fn, args in ((youtube_items, ("달란트택스 영상", "채널 전체 보기", "https://www.youtube.com/@안낼세금/videos", "yt")),
                     (blog_items, ("달란트 택스 칼럼", "블로그 전체 보기", f"https://blog.naver.com/{BLOG_ID}", "blog"))):
        try:
            items = fn()
            if not items:
                raise RuntimeError("no items")
            parts.append(column(*args, items))
        except Exception as ex:
            # 가져오지 못하면 기존 내용을 그대로 둔다
            print(f"{fn.__name__} failed: {ex}", file=sys.stderr)
            kind = args[3]
            m = re.search(r'  <div class="feed %s">.*?\n  </div>' % kind, old, re.S)
            if m:
                parts.append(m.group(0))
    if not parts:
        sys.exit("가져온 내용이 없습니다")
    new = "\n" + "\n".join(parts) + "\n  "
    if new == old:
        print("변경 없음")
        return
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(page.replace(START + old + END, START + new + END))
    print("index.html 갱신")


if __name__ == "__main__":
    main()
