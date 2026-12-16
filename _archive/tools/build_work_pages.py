"""Create one page per archived work in _works/, for search engines and Google Scholar.

Each page is a small Markdown file: front matter (title, description, work id) and the
abstract as its body. Everything else on the page (authors, dates, files, structured data)
comes from _data/writing.json and _data/cis_archive.json through _layouts/work.html.

Existing files are left alone so hand edits survive; pass --force to rewrite them.

    python3 -I _archive/tools/build_work_pages.py [--force]
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FORCE = "--force" in sys.argv

writing = json.load(open(os.path.join(REPO, "_data", "writing.json")))
archive = {w["id"]: w for w in json.load(open(os.path.join(REPO, "_data", "cis_archive.json")))["works"]}

# Plain abstracts where the publisher's blurb reads as an announcement or says too little.
ABSTRACTS = {
    "2024-11-29-ai-for-healthcare-data-supply-chain-auditability": (
        "A study of how AI systems for healthcare in India are developed and deployed, and how AI audits "
        "are perceived and carried out. Drawing on mixed-methods research that maps the data supply chain behind "
        "these technologies, the report examines the auditing practices of technology companies and healthcare "
        "institutions, and suggests practices that organisations in India can adopt to improve AI auditability."
    ),
    "2025-01-10-privacy-policy-framework-mental-health-apps": (
        "An analysis of the privacy policies of mental health apps in India, and a framework for "
        "making them legally compliant and user-centric. The report finds significant gaps in the "
        "structure and content of these policies. Its framework covers what the Digital Personal "
        "Data Protection Act 2023 requires, such as consent, its withdrawal and the rights of data "
        "principals; how users\u2019 data will be used; and provisions for third-party integrations "
        "and data retention."
    ),
    "2022-06-27-making-voices-heard": (
        "A study of the privacy, inclusivity and accessibility of voice interfaces in India, "
        "undertaken with support from the Mozilla Corporation. The final report is accompanied "
        "by a policy brief, a design brief, case studies and literature surveys."
    ),
    "2020-02-12-comments-pdp-bill-2019": (
        "The Centre for Internet and Society's comments on the Personal Data Protection Bill, 2019, "
        "which was introduced in the Lok Sabha on 11 December 2019. The submission includes general "
        "comments, detailed comments and an annotated version of the Bill."
    ),
    "2019-06-30-sep-litigation-joining-the-dots": (
        "This paper chronicles mobile device standard-essential patent (SEP) litigation in India. "
        "It covers the lawsuits filed in the Delhi High Court and the complaints made to the "
        "Competition Commission of India that were reported in reliable sources up to "
        "20 September 2018. It was an output of the Pervasive Technologies project."
    ),
    "2018-01-26-ai-in-india-compendium": (
        "Artificial intelligence (AI) is fast emerging as a key technological paradigm in different "
        "sectors across the globe, including India. This compendium brings together case studies on "
        "AI in healthcare, manufacturing and services, banking and finance, and governance in India."
    ),
    "2023-04-28-wipo-sccr-43-notes-day-1": (
        "Notes from the first three days of the 43rd session of WIPO's Standing Committee on "
        "Copyright and Related Rights (SCCR 43). " + archive["2023-04-28-wipo-sccr-43-notes-day-1"]["summary"]
    ),
}
SLUGS = {"2023-04-28-wipo-sccr-43-notes-day-1": "wipo-sccr-43-notes"}


def slug_for(work_id):
    return SLUGS.get(work_id) or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", work_id)


def meta_description(text, limit=160):
    """Whole sentences up to the limit; cut at a word only if the first sentence is too long."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    out = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if len(out) + len(sentence) + 1 > limit:
            break
        out = (out + " " + sentence).strip()
    if out:
        return out
    return text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:–-") + "…"


def yaml_str(s):
    return json.dumps(s, ensure_ascii=False)  # JSON strings are valid YAML scalars


out_dir = os.path.join(REPO, "_works")
os.makedirs(out_dir, exist_ok=True)
written, kept, slugs = 0, 0, set()
for item in writing:
    wid = item.get("archive")
    if not wid:
        continue
    slug = slug_for(wid)
    assert slug not in slugs, slug
    slugs.add(slug)
    path = os.path.join(out_dir, slug + ".md")
    if os.path.exists(path) and not FORCE:
        kept += 1
        continue
    abstract = ABSTRACTS.get(wid) or archive[wid]["summary"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("---\n")
        f.write(f"title: {yaml_str(item['title'])}\n")
        f.write(f"description: {yaml_str(meta_description(abstract))}\n")
        f.write(f"date: {item['date']}\n")  # publication date, for search engines
        f.write(f"work: {wid}\n")
        f.write("---\n")
        f.write(" ".join(abstract.split()) + "\n")
    written += 1
print(f"{written} pages written, {kept} kept as they were, in _works/")
