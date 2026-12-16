"""Organise downloaded CIS material into the site repo and render web pages to PDF.

Usage: python3 -I cis_organize.py <cis-data dir> <repo dir> <chrome-headless-shell path>

Writes:
  <repo>/assets/writing/cis/<id>/...        original PDFs + web-page.pdf (served by the site)
  <repo>/_archive/cis/<id>.html             raw HTML of the CIS page (not served; Jekyll skips _ folders)
  <repo>/_data/cis_archive.json             inventory (converted to YAML afterwards)
"""
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

DATA, REPO, CHROME = sys.argv[1], sys.argv[2], sys.argv[3]
MONTHS = {m: i for i, m in enumerate(
    "january february march april may june july august september october november december".split(), 1)}

# slug -> (id, type, shweta_role, zenodo, overrides)
# zenodo: "yes" = CIS original under CC BY 4.0; "no" = op-ed first published elsewhere (check rights);
#         "ask" = Shweta is a contributor, not an author
WORKS = {
    "ai-and-healthcare-in-india-looking-forward": ("2017-12-16-ai-and-healthcare-in-india-looking-forward", "report", "author", "yes", {}),
    "artificial-intelligence-in-india-a-compendium": ("2018-01-26-ai-in-india-compendium", "report", "ecosystem mapping", "ask",
        {"authors": "Reports by Elonnai Hickok, Amber Sinha, Yesha Paul, Udbhav Tiwari, Geethanjali Jujjavarapu, Saman Goudarzi, Arindrajit Basu; ecosystem mapping by Shweta Mohandas"}),
    "people-driven-and-tech-enabled-2013-how-ai-and-ml-are-changing-the-future-of-cyber-securit": ("2018-03-11-ai-ml-and-cyber-security-in-india", "article", "author", "yes", {}),
    "niti-aayog-discussion-paper-an-aspirational-step-towards-india2019s-ai-policy": ("2018-06-13-niti-aayog-ai-discussion-paper", "report", "co-author", "yes", {}),
    "the-ai-task-force-report-the-first-steps-towards-indias-ai-framework": ("2018-06-27-ai-task-force-report", "report", "co-author", "yes", {}),
    "comments-to-the-personal-data-protection-bill": ("2018-07-28-comments-pdp-bill-2018", "policy-submission", "co-author", "yes",
        {"date": "2018-07-28", "authors_note": "Authors from the PDF: Amber Sinha, Elonnai Hickok, Shweta Mohandas and others; the CIS page credits Pranav M B as poster."}),
    "newslaundry-elonnai-hickok-vipul-kharbanda-shweta-mohandas-and-pranav-bidare-december-27-2": ("2018-12-27-interception-order-newslaundry", "op-ed", "co-author", "no", {"date": "2018-12-27", "first_published": "Newslaundry"}),
    "newslaundry-elonnai-hickok-and-shweta-mohandas-january-14-2019-dna-bill-has-a-sequence-of-": ("2019-01-14-dna-bill-newslaundry", "op-ed", "co-author", "no", {"date": "2019-01-14", "first_published": "Newslaundry"}),
    "aayush-rathi-and-shweta-mohandas-april-30-2019-fintech-in-india-a-study-of-privacy-and-sec": ("2019-04-30-fintech-privacy-and-security-commitments", "report", "co-author", "yes", {}),
    "rohini-lakshane-and-shweta-mohandas-june-30-2019-joining-the-dots-in-india-s-big-ticket-mo": ("2019-06-30-sep-litigation-joining-the-dots", "article", "co-author", "yes", {"also": "SSRN: https://ssrn.com/abstract=3120364"}),
    "the-wire-shweta-mohandas-july-30-2019-in-india-privacy-policies-of-fintech-companies-pay-l": ("2019-07-30-fintech-privacy-policies-the-wire", "op-ed", "author", "no", {"date": "2019-07-30", "first_published": "The Wire"}),
    "ai-for-good-event-report-on-workshop-conducted-at-unbox-festival": ("2019-10-09-ai-for-good-unbox-workshop", "event-report", "co-author", "yes", {}),
    "making-voices-heard-project-announcement": ("2019-12-05-making-voices-heard-announcement", "article", "author", "yes", {}),
    "comments-to-the-personal-data-protection-bill-2019": ("2020-02-12-comments-pdp-bill-2019", "policy-submission", "co-author", "yes", {}),
    "comments-to-national-digital-health-mission-health-data-management-policy": ("2020-10-05-comments-ndhm-health-data-policy", "policy-submission", "co-author", "yes", {}),
    "the-pdp-bill-2019-through-the-lens-of-privacy-by-design": ("2020-11-12-pdp-bill-privacy-by-design", "report", "co-author", "yes", {}),
    "depacomments1": ("2020-11-30-comments-depa", "policy-submission", "co-author", "yes",
        {"date": "2020-11-30", "title": "Comments and Recommendations to the Data Empowerment and Protection Architecture (DEPA)",
         "authors": "Shweta Reddy, Pallavi Bedi, Anubha Sinha, Shweta Mohandas"}),
    "inputs-to-report-on-non-personal-data-governance-framework": ("2020-12-30-inputs-npd-governance-framework", "policy-submission", "co-author", "yes",
        {"authors": "Aayush Rathi, Aman Nair, Ambika Tandon, Pallavi Bedi, Sapni Krishna, Shweta Mohandas; reviewed by Sumandro Chattapadhyay"}),
    "the-boss-will-see-you-now-the-growth-of-workplace-surveillance-in-india-is-data-protection": ("2020-12-31-workplace-surveillance-in-india", "article", "co-author", "yes", {"date": "2020-12-31"}),
    "comments-and-recommendations-to-the-guidelines-for-201cinfluencer-advertising-on-digital-m": ("2021-04-05-comments-influencer-advertising-guidelines", "policy-submission", "co-author", "yes",
        {"missing": "Attached PDF (internet-governance/files/influencers-guidelines-comments) returns 404 on CIS; recover from the Wayback Machine."}),
    "pallavi-bedi-and-shweta-mohandas-cis-comments-on-data-protection-bill": ("2022-02-14-comments-data-protection-bill-2021", "policy-submission", "co-author", "yes", {}),
    "comments-on-indea-2-0": ("2022-02-27-comments-indea-2", "policy-submission", "co-author", "yes",
        {"date": "2022-02-27", "title": "Comments on InDEA 2.0", "authors": "Divyank Katira, Shweta Mohandas, Shruti Trikanand"}),
    "ijlt-shweta-mohandas-and-anamika-kundu-march-6-2022-nothing-to-kid-about-childrens-data-un": ("2022-03-06-childrens-data-ijlt", "op-ed", "co-author", "no", {"date": "2022-03-06", "first_published": "Indian Journal of Law and Technology blog"}),
    "news-nine-shweta-mohandas-and-anamika-kundu-personal-data-protection-bill-must-examine-dat": ("2022-03-30-pdp-bill-pandemic-news9", "op-ed", "co-author", "no", {"first_published": "News9"}),
    "making-voices-heard": ("2022-06-27-making-voices-heard", "report", "author", "yes", {}),
    "cis-statement-in-wipo-sccr-43": ("2023-03-28-cis-statement-wipo-sccr-43", "policy-submission", "co-author", "yes", {}),
    "wipo-sccr-43-notes-from-day-1": ("2023-04-28-wipo-sccr-43-notes-day-1", "article", "author", "yes", {}),
    "wipo-sccr-43-notes-from-day-2": ("2023-04-27-wipo-sccr-43-notes-day-2", "article", "author", "yes", {}),
    "wipo-sccr-43-notes-from-day-3": ("2023-04-28-wipo-sccr-43-notes-day-3", "article", "author", "yes", {}),
    "quint-shweta-mohandas-and-pallavi-bedi-june-19-2023-cowin-data-breach-health-sensitive-det": ("2023-06-19-cowin-breach-the-quint", "op-ed", "co-author", "no", {"date": "2023-06-19", "first_published": "The Quint"}),
    "health-data-management-policies": ("2023-07-10-health-data-policies-eu-and-india", "article", "author", "yes", {}),
    "cis-comments-to-telecommunications-bill-2023": ("2023-12-22-comments-telecommunications-bill-2023", "policy-submission", "co-author", "yes",
        {"date": "2023-12-22", "title": "CIS Comments to the Draft Telecommunications Bill, 2023", "authors": "Isha Suri, Nishant Shankar, Shweta Mohandas, Vipul Kharbanda"}),
    "ai-for-healthcare-understanding-data-supply-chain-and-auditability-in-india": ("2024-11-29-ai-for-healthcare-data-supply-chain-auditability", "report", "co-author", "yes",
        {"authors": "Research and writing by Amrita Sengupta (PI), Shweta Mohandas (Co-PI), Abhineet Nayyar, Chetna VM, Puthiya Purayil Sneha, Yatharth; research support by Anjana R Nair and Pallavi Bedi; reviewed by Divij Joshi, Pallavi Bedi and Sunita Sheel Bandewar",
         "licence": "CC BY-SA 4.0"}),  # stated in the report; CIS pages are otherwise CC BY 4.0
    "privacy-policy-framework-for-indian-metal-health-apps": ("2025-01-10-privacy-policy-framework-mental-health-apps", "report", "co-author", "yes",
        {"authors": "Chakshu Sang and Shweta Mohandas; reviewed by Pallavi Bedi and Isha Suri; copy editing by The Clean Copy"}),
}
# Same file as the FinTech report attachment; folded into that work.
MERGED_INTO = {"hewlett-a-study-of-fintech-companies-and-their-privacy-policies": "aayush-rathi-and-shweta-mohandas-april-30-2019-fintech-in-india-a-study-of-privacy-and-sec"}
EXCLUDED = {"guide-to-personal-data-protection-bill": "Written by Shweta Reddy, not Shweta Mohandas."}
# Compendium parts: file name -> (title, credited authors, Shweta's credit)
COMPENDIUM_PARTS = {
    "ai-and-healthcare-report.pdf": ("Artificial Intelligence in the Healthcare Industry in India", "Report by Yesha Paul, Elonnai Hickok, Amber Sinha, Udbhav Tiwari; ecosystem mapping by Shweta Mohandas, Sidharth Ray, Elonnai Hickok"),
    "AIManufacturingandServices_Report_02.pdf": ("AI and the Manufacturing and Services Industry in India", "Report by Geethanjali Jujjavarapu, Elonnai Hickok, Amber Sinha; mapping by Shweta Mohandas and Sidharth Ray"),
    "ai-and-governance-case-study-pdf.pdf": ("Artificial Intelligence in the Governance Sector in India (working draft)", "Report by Arindrajit Basu, Elonnai Hickok; ecosystem mapping by Shweta Mohandas, Anamika Kundu"),
    "ai-in-banking-and-finance.pdf": ("AI in Banking and Finance (working draft)", "Report by Saman Goudarzi, Elonnai Hickok, Amber Sinha; edited by Shyam Ponappa; mapping by Shweta Mohandas"),
}


def iso(d):
    if not d:
        return None
    m = re.match(r"(\d{1,2}) (\w+),? (\d{4})", d)
    if not m:
        return None
    return f"{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main_region(s):
    s = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", s)
    i = s.find("documentFirstHeading")
    j = s.find("documentActions", i)
    if j < 0:
        j = s.find("viewlet-below-content", i)
    i = s.rfind("<h1", 0, i)
    region = s[i:j if j > 0 else None]
    # drop the unclosed tag fragment at the cut and any CIS share widgets
    region = region[: region.rfind("<")] if region.rstrip().endswith('class="') or region.rstrip()[-1:] == '"' else region
    return region


TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><base href="{base}">
<title>{title}</title>
<style>
@page {{ margin: 18mm 16mm; }}
body {{ font: 11pt/1.55 Georgia, 'Times New Roman', serif; color: #111; max-width: 46em; margin: 0 auto; }}
.archival {{ font: 8.5pt/1.45 -apple-system, Helvetica, Arial, sans-serif; color: #444; border: 1px solid #ccc; padding: .6em .8em; margin-bottom: 1.4em; }}
.archival a {{ color: #444; word-break: break-all; }}
h1 {{ font-size: 20pt; line-height: 1.2; margin: .2em 0 .3em; }}
.byline {{ font: 10pt -apple-system, Helvetica, Arial, sans-serif; color: #333; margin-bottom: 1.2em; }}
img {{ max-width: 100%; height: auto; }}
table {{ border-collapse: collapse; font-size: 9.5pt; }} td, th {{ border: 1px solid #bbb; padding: 3px 6px; vertical-align: top; }}
a {{ color: #0b4f8a; }} .documentByLine, .documentActions, #viewlet-social-like {{ display: none; }}
</style></head><body>
<div class="archival">Archival copy. Originally published by the Centre for Internet and Society, India{date_part}.<br>
Original address: <a href="{url}">{url}</a><br>
CIS publishes its work under the Creative Commons Attribution 4.0 licence (CC BY 4.0). Saved on {today}.</div>
<div class="byline">{authors}</div>
{region}
</body></html>"""


def render(entry, out_pdf):
    raw = open(os.path.join(DATA, "html", entry["slug"] + ".html"), encoding="utf-8", errors="replace").read()
    region = main_region(raw)
    date = entry.get("date_iso")
    doc = TEMPLATE.format(
        base=html.escape(entry.get("final_url") or entry["url"]),
        title=html.escape(entry["title"]),
        date_part=f" on {datetime.date.fromisoformat(date).strftime('%-d %B %Y')}" if date else "",
        url=html.escape(entry["url"]),
        today=datetime.date.today().strftime("%-d %B %Y"),
        authors=html.escape(entry.get("authors") or ""),
        region=region,
    )
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(doc)
        tmp = f.name
    try:
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        "--run-all-compositor-stages-before-draw", "--virtual-time-budget=15000",
                        f"--print-to-pdf={out_pdf}", "file://" + tmp],
                       check=True, capture_output=True, timeout=120)
    finally:
        os.unlink(tmp)


def main():
    inv = {e["slug"]: e for e in json.load(open(os.path.join(DATA, "inventory.json")))}
    out = []
    for slug, (wid, wtype, role, zen, ov) in WORKS.items():
        e = inv[slug]
        title = ov.get("title") or e.get("title")
        authors = ov.get("authors") or e.get("authors_clean") or e.get("authors")
        date = ov.get("date") or iso(e.get("date"))
        folder = os.path.join(REPO, "assets", "writing", "cis", wid)
        os.makedirs(folder, exist_ok=True)
        downloads = list(e.get("downloads") or [])
        for other, target in MERGED_INTO.items():
            if target == slug:
                downloads += inv[other].get("downloads") or []
        files, seen = [], set()
        for d in downloads:
            p = d.get("path")
            if not p or not os.path.exists(p):
                continue
            h = sha(p)
            if h in seen:
                continue
            # the 2021 comments page also links the 2019 PDF; keep that file only with the 2019 work
            if slug.startswith("pallavi-bedi") and os.path.basename(p) == "cis-comments-pdp-bill-2019.pdf":
                continue
            seen.add(h)
            name = os.path.basename(p)
            shutil.copy(p, os.path.join(folder, name))
            f = {"file": f"/assets/writing/cis/{wid}/{name}", "source_url": d.get("final_url") or d.get("url"),
                 "bytes": os.path.getsize(p), "sha256": h}
            if slug == "artificial-intelligence-in-india-a-compendium" and name in COMPENDIUM_PARTS:
                f["title"], f["credits"] = COMPENDIUM_PARTS[name]
            files.append(f)
        entry = {"id": wid, "title": title, "date": date, "authors": authors, "shweta_role": role, "type": wtype,
                 "publisher": "Centre for Internet and Society, India", "original_url": e["url"],
                 "licence": ov.get("licence", "CC BY 4.0"), "zenodo": zen}
        for k in ("first_published", "also", "missing", "authors_note"):
            if k in ov:
                entry[k] = ov[k]
        if e.get("kind") == "page":
            e2 = dict(e, title=title, authors=authors, date_iso=date)
            pdf = os.path.join(folder, "web-page.pdf")
            render(e2, pdf)
            files.append({"file": f"/assets/writing/cis/{wid}/web-page.pdf", "source_url": e["url"],
                          "bytes": os.path.getsize(pdf), "sha256": sha(pdf), "note": "Archival PDF of the CIS web page"})
            os.makedirs(os.path.join(REPO, "_archive", "cis"), exist_ok=True)
            shutil.copy(os.path.join(DATA, "html", slug + ".html"), os.path.join(REPO, "_archive", "cis", wid + ".html"))
        entry["files"] = files
        out.append(entry)
        print(f"{wid:58} {len(files)} file(s) {sum(f['bytes'] for f in files)/1e6:.2f} MB", flush=True)
    out.sort(key=lambda x: x["date"] or "")
    os.makedirs(os.path.join(REPO, "_data"), exist_ok=True)
    json.dump({"excluded": EXCLUDED, "works": out}, open(os.path.join(REPO, "_data", "cis_archive.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
