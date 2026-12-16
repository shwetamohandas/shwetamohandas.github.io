"""Create Zenodo draft records for the works in _data/cis_archive.json.

Drafts are private until someone publishes them in Zenodo. This script never publishes.

Usage (from the repo root):
  python3 -I _archive/tools/zenodo_deposit.py --dry-run            # show what would be uploaded
  python3 -I _archive/tools/zenodo_deposit.py --sandbox            # drafts on sandbox.zenodo.org (test account)
  python3 -I _archive/tools/zenodo_deposit.py                      # drafts on zenodo.org
  options: --only <work id> (repeatable), --orcid <0000-0000-0000-0000>, --include-ask

The access token is read from the file named by ZENODO_TOKEN_FILE, default ~/.config/zenodo/token
(sandbox: ~/.config/zenodo/sandbox-token). Create it in Zenodo under Applications > Personal access
tokens with the deposit:write scope only. The token is never printed.
"""
import argparse
import json
import os
import sys
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(REPO, "_data", "cis_archive.json")
AFFILIATION = "Centre for Internet and Society, India"
ORGS = {"Centre for Internet and Society"}


def zname(name):
    if name in ORGS:
        return name
    parts = name.split()
    return f"{parts[-1]}, {' '.join(parts[:-1])}" if len(parts) > 1 else name


def metadata(w, orcid):
    creators = []
    for n in w["creators"]:
        c = {"name": zname(n), "affiliation": AFFILIATION}
        if n == "Shweta Mohandas" and orcid:
            c["orcid"] = orcid
        creators.append(c)
    contributors = [{"name": zname(c["name"]), "type": c["role"], "affiliation": AFFILIATION}
                    for c in w.get("contributors", [])]
    desc = f"<p>{w['summary']}</p>" if w.get("summary") else ""
    desc += (f"<p>Originally published by the Centre for Internet and Society, India"
             f"{' on ' + w['date'] if w.get('date') else ''}: <a href=\"{w['original_url']}\">{w['original_url']}</a>. "
             f"Credits as published: {w['authors']}.</p>"
             f"<p>Deposited for long-term preservation. Shared under the {w.get('licence', 'CC BY 4.0')} licence.</p>")
    md = {
        "upload_type": "publication",
        "publication_type": w["zenodo_type"],
        "title": w["title"],
        "creators": creators,
        "description": desc,
        "access_right": "open",
        "license": {"CC BY 4.0": "cc-by-4.0", "CC BY-SA 4.0": "cc-by-sa-4.0"}[w.get("licence", "CC BY 4.0")],
        "publication_date": w["date"],
        "imprint_publisher": AFFILIATION,
        "related_identifiers": [{"identifier": w["original_url"], "relation": "isIdenticalTo",
                                 "resource_type": "publication-" + w["zenodo_type"]}],
        "keywords": ["India", "technology policy", "Centre for Internet and Society"],
    }
    if contributors:
        md["contributors"] = contributors
    return md


def api(method, url, token, body=None, data=None, ctype="application/json"):
    headers = {"Authorization": f"Bearer {token}"}
    if body is not None:
        data = json.dumps(body).encode()
    if data is not None:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=600) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sandbox", action="store_true")
    ap.add_argument("--only", action="append")
    ap.add_argument("--orcid")
    ap.add_argument("--include-ask", action="store_true", help="also deposit works marked zenodo: ask")
    a = ap.parse_args()
    base = "https://sandbox.zenodo.org" if a.sandbox else "https://zenodo.org"
    key = "zenodo_sandbox_draft" if a.sandbox else "zenodo_draft"
    d = json.load(open(DATA))
    allowed = {"yes", "ask"} if a.include_ask else {"yes"}
    works = [w for w in d["works"] if w["zenodo"] in allowed and (not a.only or w["id"] in a.only)]
    token = None
    if not a.dry_run:
        default = "~/.config/zenodo/sandbox-token" if a.sandbox else "~/.config/zenodo/token"
        path = os.path.expanduser(os.environ.get("ZENODO_TOKEN_FILE", default))
        token = open(path).read().strip()
    for w in works:
        files = [f for f in w["files"]]
        md = metadata(w, a.orcid)
        if a.dry_run:
            size = sum(f["bytes"] for f in files) / 1e6
            print(f"{w['date']}  {w['title'][:70]}\n    {md['publication_type']}; creators: "
                  f"{'; '.join(c['name'] for c in md['creators'])}; {len(files)} file(s), {size:.1f} MB")
            continue
        if w.get(key):
            print("skip (draft exists):", w["id"], w[key]["url"])
            continue
        dep = api("POST", f"{base}/api/deposit/depositions", token, body={})
        bucket = dep["links"]["bucket"]
        for f in files:
            name = os.path.basename(f["file"])
            if name == "web-page.pdf":
                name = "cis-web-page.pdf"
            with open(os.path.join(REPO, f["file"].lstrip("/")), "rb") as fh:
                api("PUT", f"{bucket}/{name}", token, data=fh.read(), ctype="application/octet-stream")
        api("PUT", f"{base}/api/deposit/depositions/{dep['id']}", token, body={"metadata": md})
        w[key] = {"id": dep["id"], "url": f"{base}/deposit/{dep['id']}"}
        json.dump(d, open(DATA, "w"), indent=1, ensure_ascii=False)
        print("draft:", w["id"], w[key]["url"], flush=True)


if __name__ == "__main__":
    sys.exit(main())
