"""Fetch CIS pages, extract metadata, check authorship, download attached files.

Usage: python3 -I cis_scrape.py <urls.txt> <outdir>
Writes <outdir>/inventory.json, <outdir>/html/<slug>.html, <outdir>/files/<slug>/<name>
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) personal-archive-script"
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.status, r.headers.get("Content-Type", ""), r.geturl(), r.read()


def text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def slug_for(url):
    path = urllib.parse.urlparse(url).path.rstrip("/")
    if path.endswith("/view"):
        path = path[: -len("/view")]
    s = path.split("/")[-1]
    s = urllib.parse.unquote(s)
    s = re.sub(r"\.pdf$", "", s, flags=re.I)
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:90]


def parse_page(raw, url):
    s = raw.decode("utf-8", "replace")
    s_clean = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", s)
    title = None
    m = re.search(r'<h1[^>]*class="[^"]*documentFirstHeading[^"]*"[^>]*>([\s\S]*?)</h1>', s_clean)
    if m:
        title = text(m.group(1))
    if not title:
        m = re.search(r"<title>([\s\S]*?)</title>", s_clean)
        title = text(m.group(1)).split(" — ")[0] if m else None
    m = re.search(r'<meta[^>]+content="([^"]*)"[^>]+name="description"', s) or re.search(
        r'<meta[^>]+name="description"[^>]+content="([^"]*)"', s)
    desc = html.unescape(m.group(1)).strip() if m else ""
    authors = None
    m = re.search(r'portletAuthorInfo[^>]*>([\s\S]*?)</(?:dl|div|ul)>', s_clean)
    if m:
        authors = text(m.group(1))
        authors = re.sub(r"^Author\s*", "", authors)
        authors = re.sub(r"\s+(Blog|News|Event|Page|File|Folder|Article|Collection)$", "", authors)
    date = None
    i = s_clean.find("Filed under")
    region = s_clean[i:] if i >= 0 else s_clean
    m = re.search(r"\b(\d{1,2} (?:%s),? \d{4})\b" % MONTHS, text(region[:4000]))
    if m:
        date = m.group(1)
    files = set()
    for href in re.findall(r'href="([^"]+)"', s_clean):
        h = urllib.parse.urljoin(url, html.unescape(href))
        host = urllib.parse.urlparse(h).netloc
        if "cis-india.org" not in host:
            continue
        if "/at_download/" in h or re.search(r"\.pdf($|[?#])", h, re.I) or re.search(r"\.pdf/view$", h, re.I):
            files.add(h.split("#")[0])
    body_has_name = "Shweta Mohandas" in text(s_clean)
    return {
        "title": title,
        "description": desc,
        "authors": authors,
        "date": date,
        "attachments": sorted(files),
        "mentions_shweta_mohandas": body_has_name,
    }


def download(url, dest_dir):
    if re.search(r"\.pdf/view$", url, re.I):
        url = url[: -len("/view")]
    status, ctype, final, data = fetch(url)
    name = None
    m = re.search(r"/([^/]+)/at_download/file", final)
    if m:
        name = m.group(1)
    else:
        name = urllib.parse.unquote(final.rstrip("/").split("/")[-1])
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-")
    if "pdf" in ctype.lower() and not name.lower().endswith(".pdf"):
        name += ".pdf"
    os.makedirs(dest_dir, exist_ok=True)
    path = os.path.join(dest_dir, name)
    with open(path, "wb") as f:
        f.write(data)
    return {"url": url, "final_url": final, "content_type": ctype, "bytes": len(data), "path": path}


def main():
    urls_file, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.join(outdir, "html"), exist_ok=True)
    urls = [u.strip() for u in open(urls_file) if u.strip() and not u.startswith("#")]
    inventory = []
    for url in urls:
        slug = slug_for(url)
        entry = {"url": url, "slug": slug}
        try:
            fetch_url = url[: -len("/view")] if re.search(r"\.pdf/view$", url, re.I) else url
            status, ctype, final, raw = fetch(fetch_url)
            entry.update({"status": status, "final_url": final, "content_type": ctype})
            if "pdf" in ctype.lower():
                d = os.path.join(outdir, "files", slug)
                os.makedirs(d, exist_ok=True)
                p = os.path.join(d, slug + ".pdf")
                open(p, "wb").write(raw)
                entry["kind"] = "pdf"
                entry["downloads"] = [{"url": final, "bytes": len(raw), "path": p, "content_type": ctype}]
            else:
                open(os.path.join(outdir, "html", slug + ".html"), "wb").write(raw)
                entry["kind"] = "page"
                entry.update(parse_page(raw, final))
                entry["downloads"] = []
                for a in entry["attachments"]:
                    time.sleep(1.5)
                    try:
                        entry["downloads"].append(download(a, os.path.join(outdir, "files", slug)))
                    except Exception as e:  # noqa: BLE001
                        entry["downloads"].append({"url": a, "error": repr(e)})
        except Exception as e:  # noqa: BLE001
            entry["error"] = repr(e)
        inventory.append(entry)
        print(json.dumps({k: entry.get(k) for k in ("slug", "status", "kind", "date", "authors", "error")}), flush=True)
        time.sleep(1.5)
    json.dump(inventory, open(os.path.join(outdir, "inventory.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
