"""Create one page per work in _works/, for readers, search engines and Google Scholar.

Every entry in _data/writing.json gets a page, at /writing/<slug>/, where readers find the
abstract and the links to read it. Each page is a small Markdown file: front matter (title,
description, work id) and the abstract as its body. Everything else on the page (authors, dates,
files, structured data) comes from _data/writing.json and _data/cis_archive.json through
_layouts/work.html. Works archived from CIS default to their archive summary; works published
elsewhere need an abstract in ABSTRACTS below.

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

# Plain abstracts where the publisher's blurb reads as an announcement or says too little, and
# for works published elsewhere, which have no archive summary. Keyed by the entry's id.
ABSTRACTS = {
    "2026-11-30-is-your-doctor-an-app-now": (
        "A four-country study of the digital health tools used within public healthcare systems in the UK, "
        "India, Thailand and Indonesia. Drawing on desk research, interviews with patients and experts, and a "
        "C-HELP survey of 107 respondents in India, the report raises concerns about privacy, security, equity, "
        "bias and effectiveness. It calls for dedicated digital health technology assessment (dHTA), to evaluate "
        "clinical and cost-effectiveness alongside safety, rights, equity and wider effects on health systems, "
        "complementing medical device regulation."
    ),
    "2026-07-27-submission-national-health-research-policy-2026": (
        "C-HELP\u2019s comments on chapters 4, 5 and 6 of the Draft National Health Research Policy 2026, sent to "
        "the Department of Health Research. They cover enabling systems for research, including public\u2013private "
        "partnerships; ethics, integrity and quality standards, including data access and governance; and the "
        "translation of research into public benefit. The submission asks that all public\u2013private partnership "
        "agreements under the policy be placed in the public domain, in line with the Right to Information Act, "
        "2005, and that they set out clear arrangements for data governance and accountability, so that research "
        "serves national and public health interests."
    ),
    "2026-07-01-imaginary-of-informed-consent": (
        "Can informed consent, as set out in India\u2019s Digital Personal Data Protection Act 2023, justify using "
        "health data to train AI models? This paper traces how consent moved from medical research into today\u2019s "
        "data protection laws, and shows the structural limits of consent-based frameworks when applied to AI: "
        "patients are asked to consent to medical procedures, to the creation of digital health records and, "
        "implicitly, to the training of future AI models."
    ),
    "2026-04-01-cost-or-benefit-ai-medical-practitioners": (
        "An essay on how medical practitioners use AI in their research and practice, the new challenges it "
        "brings and the benefits they see. Based on primary research with medical professionals, it also briefly "
        "reviews the impact of generative AI on community health workers in India, and suggests a more careful "
        "approach to adopting AI in healthcare, so that it does not place undue burden on healthcare professionals "
        "in the short to medium term."
    ),
    "2024-06-29-privacy-policy-preparedness-digital-health": (
        "India has been building a digital health ecosystem, with health IDs (ABHA numbers) and policies on health "
        "data management and insurance. This paper looks at three conditions for that ecosystem to benefit both "
        "providers and receivers of healthcare: privacy, under a Digital Personal Data Protection Act 2023 that "
        "removed several protections earlier drafts gave to health data; policy, where health data policies are "
        "scattered and often do not refer to each other; and preparedness, the capacity of the healthcare industry "
        "and the government to run a digital health ecosystem. It recommends defining health data clearly, in the "
        "Act or in a dedicated law such as DISHA, and making health data policies clearer and more comprehensive."
    ),
    "2017-10-09-patents-windows-or-walls": (
        "India\u2019s Council of Scientific and Industrial Research (CSIR) files more patents than any other publicly "
        "funded research body in the country. Yet it was set up to collect and spread information on research. "
        "This paper traces CSIR\u2019s shift from dissemination to patenting, and attributes it to changes "
        "in management style and to outside pressures. Drawing on patent non-assertion pledges and open licences "
        "offered by private-sector patent holders, it argues that CSIR should adopt an open licensing policy for "
        "all its patents."
    ),
    "2023-09-29-deceptive-design-voice-interfaces": (
        "How voice interfaces could be designed to steer people against their interests, and what that means "
        "in India. Drawing on the authors’ study of voice interfaces in India, the article looks at "
        "patterns such as cumbersome opt-outs, options that are hard to discover, third-party apps that speak "
        "in the assistant’s own voice, tone used to nudge choices, and recording without notice. It shows "
        "how these widen existing gaps in language support, accessibility and privacy, and ends with "
        "recommendations for designers and policymakers."
    ),
    "2021-07-29-finding-needles-in-haystacks": (
        "An analysis of the provision on automated filtering in India\u2019s Information Technology (Intermediary "
        "Guidelines and Digital Media Ethics Code) Rules, 2021. Notified on 25 February 2021, the Rules extended "
        "the range of intermediaries to include curated-content platforms, such as Netflix, and digital news "
        "publications. The post reads the filtering provision in the context of the growing use of automated "
        "content moderation."
    ),
    "2021-01-01-your-phone-number-is-not-only-yours": (
        "An exhibit for The Glass Room, by Tactical Tech, showing how a phone number can travel from the services "
        "people use to third parties they might not know about. Shweta Mohandas and Saumyaa Naidu of the Centre "
        "for Internet and Society conceptualised and researched the exhibit, which is available as a poster and "
        "a video."
    ),
    "2020-09-07-ai-in-content-moderation": (
        "Platforms and law enforcement agencies increasingly turn to artificial intelligence to moderate content "
        "online. This post looks at the tools involved, such as hash-matching and digital fingerprinting, and at "
        "their problems, including bias and a failure to understand nuance or context. It argues for human review "
        "when automated decisions are appealed, and for transparency reports that explain how automated "
        "filtering, flagging and blocking work, so that users and researchers can judge how well these tools perform."
    ),
    "2022-02-22-data-protection-bill-2021-missed-health-opportunity": (
        "Since the pandemic, people share health data, such as temperature and oxygen levels, with many places "
        "that did not collect it before. This piece examines the revised definition of health data in the Data "
        "Protection Bill 2021, released by the Joint Parliamentary Committee, which leaves much open to "
        "interpretation. It argues that the Health ID must be named in that definition: as the Health ID is not "
        "an official identifier under the Bill, it would otherwise not be protected as sensitive personal data, "
        "and could be used for profiling and targeting."
    ),
    "2017-03-24-compulsive-patent-hoarding-disorder": (
        "India\u2019s Council of Scientific and Industrial Research has filed thousands of patents at public cost, "
        "but its commercial arm has shut down for lack of funds. This piece argues that the current "
        "model of commercialising publicly funded research does not work, and proposes offering such patents to "
        "start-ups on an open, royalty-free licence that could turn into revenue sharing once an invention is "
        "commercialised."
    ),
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
    wid = item["id"]
    slug = slug_for(wid)
    assert slug not in slugs, slug
    slugs.add(slug)
    path = os.path.join(out_dir, slug + ".md")
    if os.path.exists(path) and not FORCE:
        kept += 1
        continue
    abstract = ABSTRACTS.get(wid) or archive[item["archive"]]["summary"]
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
