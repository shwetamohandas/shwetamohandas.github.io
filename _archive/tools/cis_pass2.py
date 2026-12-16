"""Second pass over saved CIS pages.

- Finds every cis-india.org link inside the main text region and downloads the ones that are PDFs.
- Cleans the author line (drops the bio CIS appends after single authors).
- Shows where 'Shweta Mohandas' appears when the author line does not include her.

Usage: python3 -I cis_pass2.py <outdir>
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


def text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def main_region(s):
    s = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", s)
    i = s.find("documentFirstHeading")
    j = s.find("documentActions", i)
    if j < 0:
        j = s.find("viewlet-below-content", i)
    if i < 0:
        return ""
    i = s.rfind("<h1", 0, i)
    return s[i:j if j > 0 else None]


def head(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.headers.get("Content-Type", ""), r.geturl()


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.headers.get("Content-Type", ""), r.geturl(), r.read()


def clean_authors(a):
    if not a:
        return a
    m = re.match(r"^(.*?)\s+(?:[A-Z][a-z]+ (?:is|was) (?:a|an|the)\b|As a\b|I am\b)", a)
    return (m.group(1) if m else a).strip()


def main():
    outdir = sys.argv[1]
    inv_path = os.path.join(outdir, "inventory.json")
    inv = json.load(open(inv_path))
    for e in inv:
        if e.get("kind") != "page":
            continue
        s = open(os.path.join(outdir, "html", e["slug"] + ".html"), encoding="utf-8", errors="replace").read()
        region = main_region(s)
        e["authors_clean"] = clean_authors(e.get("authors"))
        if "Shweta Mohandas" not in (e["authors_clean"] or ""):
            t = text(region)
            k = t.find("Shweta Mohandas")
            e["shweta_context"] = t[max(0, k - 200): k + 120] if k >= 0 else None
        have = {d.get("url") for d in e.get("downloads", [])} | {d.get("final_url") for d in e.get("downloads", [])}
        links = []
        for href in re.findall(r'href="([^"]+)"', region):
            h = urllib.parse.urljoin(e.get("final_url") or e["url"], html.unescape(href)).split("#")[0]
            if "cis-india.org" in urllib.parse.urlparse(h).netloc and h not in links:
                links.append(h)
        for h in links:
            if h in have or re.search(r"\.(png|jpe?g|gif)$", h, re.I):
                continue
            try:
                ctype, final = head(h)
                time.sleep(1)
                if "pdf" not in ctype.lower():
                    continue
                if final in have:
                    continue
                ctype, final, data = get(h)
                name = re.sub(r"[^A-Za-z0-9._-]+", "-", urllib.parse.unquote(final.rstrip("/").split("/")[-1]))
                if name in ("file", "download"):
                    name = re.sub(r"[^A-Za-z0-9._-]+", "-", final.rstrip("/").split("/")[-3])
                if not name.lower().endswith(".pdf"):
                    name += ".pdf"
                d = os.path.join(outdir, "files", e["slug"])
                os.makedirs(d, exist_ok=True)
                p = os.path.join(d, name)
                open(p, "wb").write(data)
                e.setdefault("downloads", []).append({"url": h, "final_url": final, "bytes": len(data), "path": p, "content_type": ctype, "found_by": "pass2"})
                have |= {h, final}
                print("  + pdf", e["slug"][:50], name, len(data), flush=True)
                time.sleep(1)
            except Exception as ex:  # noqa: BLE001
                print("  ! ", e["slug"][:50], h[-70:], repr(ex)[:80], flush=True)
    json.dump(inv, open(inv_path, "w"), indent=1)
    for e in inv:
        if e.get("kind") == "page":
            print(f"{e['slug'][:55]:55} | {e.get('authors_clean')}"[:170])
            if e.get("shweta_context") is not None or "Shweta Mohandas" not in (e.get("authors_clean") or ""):
                print("      context:", e.get("shweta_context"))


if __name__ == "__main__":
    main()
