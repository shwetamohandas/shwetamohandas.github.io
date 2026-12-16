"""Make sure every URL has a Wayback Machine snapshot; request one when missing.

Usage: python3 -I wayback_save.py <urls.txt> <results.json>
"""
import json
import sys
import time
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) personal-archive-script"


def get(url, timeout=180):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.geturl(), r.read()


def available(url):
    q = "https://archive.org/wayback/available?url=" + urllib.parse.quote(url, safe="")
    _, _, body = get(q, 60)
    snap = json.loads(body).get("archived_snapshots", {}).get("closest")
    return snap["url"] if snap and snap.get("available") else None


def main():
    urls = [u.strip() for u in open(sys.argv[1]) if u.strip()]
    out_path = sys.argv[2]
    try:
        results = json.load(open(out_path))
    except Exception:  # noqa: BLE001
        results = {}
    for url in urls:
        if results.get(url, {}).get("wayback"):
            continue
        res = {"wayback": None, "saved_now": False, "error": None}
        for attempt in range(4):
            try:
                snap = available(url)
                if snap:
                    res["wayback"] = snap
                    break
                status, final, _ = get("https://web.archive.org/save/" + url, 240)
                if "/web/" in final:
                    res.update(wayback=final, saved_now=True)
                    break
                time.sleep(20)
                snap = available(url)
                if snap:
                    res.update(wayback=snap, saved_now=True)
                    break
            except Exception as e:  # noqa: BLE001
                res["error"] = repr(e)[:160]
                time.sleep(30 * (attempt + 1))
        results[url] = res
        json.dump(results, open(out_path, "w"), indent=1)
        print(("OK  " if res["wayback"] else "FAIL") + (" saved " if res["saved_now"] else " had   ") + url, flush=True)
        time.sleep(8)


if __name__ == "__main__":
    main()
