"""Build _data/writing.json (display list for the Writing page) from cis_archive.json plus non-CIS work."""
import json
import os
import sys

REPO = sys.argv[1]
arch = {w["id"]: w for w in json.load(open(os.path.join(REPO, "_data", "cis_archive.json")))["works"]}
CIS = "Centre for Internet and Society"


def f(wid, name):
    path = f"/assets/writing/cis/{wid}/{name}"
    assert os.path.exists(os.path.join(REPO, path.lstrip("/"))), path
    return path


def kept(path):
    """A copy kept on the site of work published elsewhere (for example C-HELP's PDFs)."""
    assert os.path.exists(os.path.join(REPO, path.lstrip("/"))), path
    return path


def with_(names):
    names = [n for n in names if n != "Shweta Mohandas"]
    if not names:
        return None
    if len(names) > 4:
        return f"{', '.join(names[:3])} and {len(names) - 3} others"
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def cis(wid, section, pdf=None, title=None, date=None, url=None, links=None, role=None, co=None, offline_url=None):
    w = arch[wid]
    item = {
        "title": title or w["title"],
        "date": date or w["date"],
        "section": section,
        "with": with_(co if co is not None else w["creators"]),
        "venue": CIS,
        "url": f(wid, pdf) if pdf else offline_url,
        "archive": wid,
        "id": wid,  # its page in _works/ has `work: <id>`
    }
    assert item["url"], wid
    if role:
        item["role"] = role
    if links:
        item["links"] = links
    return {k: v for k, v in item.items() if v is not None}


def ext(title, date, section, venue, url, co=None, links=None, pdf=None, archive=None, pdf_label=None,
        id=None, authors=None, precision=None, source=None, credit=None):
    """Work first published outside CIS. Every item gets a page in _works/, keyed by `id`: its CIS archive
    id where the archive holds a copy, otherwise the `id` given here (a date and a short slug).
    authors: everyone credited, in order; pages without an archive record show these.
    precision: "month" or "year" where the exact day is not known.
    source: short name of the site the title links to, for the button on its page, where the venue is long.
    credit: byline wording where it is not "By"."""
    assert archive or authors, title
    item = {"title": title, "date": date, "section": section, "with": with_(authors or co or []), "venue": venue, "url": url}
    for k, v in (("authors", authors), ("precision", precision), ("source", source), ("credit", credit)):
        if v:
            item[k] = v
    if links:
        item["links"] = links
    if pdf:
        item["pdf"] = pdf
        item["pdf_label"] = "PDF Copy"
    if pdf_label:
        item["pdf_label"] = pdf_label
    if archive:
        item["archive"] = archive
    item["id"] = archive or id
    assert item["id"], title
    return {k: v for k, v in item.items() if v is not None}


MVH = "2022-06-27-making-voices-heard"
COMP = "2018-01-26-ai-in-india-compendium"
items = [
    # Reports and papers
    cis(MVH, "reports", pdf="MakingVoicesHeard_FullReport.pdf",
        title="Making Voices Heard: Privacy, Inclusivity, and Accessibility of Voice Interfaces in India",
        links=[{"label": "Policy Brief", "href": f(MVH, "MozVoice_PolicyBrief_02.pdf")},
               {"label": "Design Brief", "href": f(MVH, "MozVoice_DesignBrief_02.pdf")},
               {"label": "Project Announcement (2019)", "href": f("2019-12-05-making-voices-heard-announcement", "web-page.pdf")}]),
    # C-HELP report with Privacy International and Just Treatment, dated November 2026 (C-HELP post
    # 2 Dec 2026). Drafted for C-HELP by Shivangi Rai and Shweta Mohandas. CC BY-NC-ND 4.0, which allows
    # this unchanged copy. Copy of https://bfda9b73-bb63-4945-b64d-2477e3eb985d.usrfiles.com/ugd/bfda9b_66246eae6dfc4e9eb94ac5dd4b252a83.pdf
    # sha256 a96231464f27e5a55bb2b7e5dbbabe505935f8b495661b9d810516e4c92667e8
    # Wayback: post 20261216194816, PDF 20261216194851 (same sha256 as the copy here).
    ext("Is Your Doctor an App Now? Safety, Fairness and Privacy in Digital Health Tools", "2026-11-30", "reports",
        "C-HELP with Privacy International and Just Treatment", "https://www.c-help.org/post/is-your-doctor-an-app-now",
        id="2026-11-30-is-your-doctor-an-app-now", authors=["Shivangi Rai", "Shweta Mohandas"], precision="month",
        source="C-HELP", pdf=kept("/assets/writing/c-help/2026-11-30-is-your-doctor-an-app-now/is-your-doctor-an-app-now.pdf")),
    # Journal article (vol. 61, July 2026, 106309), all rights reserved by Elsevier, so no copy
    # on the site; the DOI leads to ScienceDirect.
    ext("The Imaginary of Informed Consent: Rethinking Approaches to Data Use for AI in Healthcare", "2026-07-01", "reports",
        "Computer Law & Security Review", "https://doi.org/10.1016/j.clsr.2026.106309",
        id="2026-07-01-imaginary-of-informed-consent", authors=["Amrita Sengupta", "Shweta Mohandas"], precision="month",
        source="ScienceDirect"),
    # Book chapter, not open access, so no copy on the site; the DOI leads to SpringerLink.
    # An earlier version is in the UN IGF DC-DAIG outcome report of the same name (8 Oct 2023).
    ext("Cost or Benefit? The Impact of AI on the Work of Medical Practitioners", "2026-04-01", "reports",
        "AI from the Global Majority (Springer Nature)", "https://doi.org/10.1007/978-3-032-07830-8_19",
        id="2026-04-01-cost-or-benefit-ai-medical-practitioners", authors=["Amrita Sengupta", "Shweta Mohandas"],
        source="Springer Nature Link"),
    cis("2025-01-10-privacy-policy-framework-mental-health-apps", "reports", pdf="privacy-policy-framework.pdf"),
    cis("2024-11-29-ai-for-healthcare-data-supply-chain-auditability", "reports",
        pdf="ai-for-healthcare-understanding-data-supply-chain-and-auditability-in-india.pdf"),
    # Panorama 2024/1, "E-health Development in Asia and Europe" (KAS, 29 June 2024), pp. 105-120.
    # All rights reserved by KAS, so no copy on the site. Wayback has the PDF (20241210094139).
    # Added to her Google Scholar profile by hand (Scholar's index doesn't have it), December 2026.
    ext("Privacy, Policy and Preparedness and the Road Towards India's Digital Health Ecosystem", "2024-06-29", "reports",
        "Panorama, Konrad-Adenauer-Stiftung", "https://www.kas.de/documents/d/politikdialog-asien/panorama_2024-1-107-122",
        id="2024-06-29-privacy-policy-preparedness-digital-health", authors=["Shweta Mohandas"], source="Konrad-Adenauer-Stiftung"),
    cis("2020-11-12-pdp-bill-privacy-by-design", "reports", pdf="the-pdp-bill-2019-through-the-lens-of-privacy-by-design.pdf"),
    cis("2019-04-30-fintech-privacy-and-security-commitments", "reports", pdf="Hewlett-A-study-of-FinTech-companies-and-their-privacy-policies.pdf"),
    cis("2018-06-27-ai-task-force-report", "articles", offline_url="(set below)"),
    cis("2018-06-13-niti-aayog-ai-discussion-paper", "articles", pdf="niti-aayog-discussion-paper.pdf"),
    cis(COMP, "reports", offline_url=f(COMP, "web-page.pdf"),
        links=[{"label": "Healthcare", "href": f(COMP, "ai-and-healthcare-report.pdf")},
               {"label": "Manufacturing and Services", "href": f(COMP, "AIManufacturingandServices_Report_02.pdf")},
               {"label": "Banking and Finance", "href": f(COMP, "ai-in-banking-and-finance.pdf")},
               {"label": "Governance", "href": f(COMP, "ai-and-governance-case-study-pdf.pdf")}]),
    cis("2017-12-16-ai-and-healthcare-in-india-looking-forward", "articles", pdf="ai-and-healthcare-report.pdf"),
    ext("Joining the Dots in India's Big-Ticket Mobile Phone SEP Litigation", "2017-10-31", "reports", "SSRN",
        "https://ssrn.com/abstract=3120364", co=["Rohini Lakshané"], archive="2019-06-30-sep-litigation-joining-the-dots",
        pdf=f("2019-06-30-sep-litigation-joining-the-dots", "web-page.pdf")),
    ext("Patents are Windows or they are Walls: Open Licensing of Publicly-funded Research", "2017-10-09", "reports", "SSRN",
        "https://ssrn.com/abstract=3307768", id="2017-10-09-patents-windows-or-walls", authors=["Feroz Ali", "Shweta Mohandas"]),
    # Policy submissions
    # C-HELP submission dated 27 July 2026, prepared by Shivangi Rai and Shweta Mohandas. No licence stated.
    # Copy of https://bfda9b73-bb63-4945-b64d-2477e3eb985d.usrfiles.com/ugd/bfda9b_aa4ab2f5b7a24b188d4a045a1e0c44b6.pdf
    # sha256 2acd73164d008952174a5cbeff52698ec246e77402c1b1a5f89bd0ced2390823
    # Wayback: post 20260807112419, PDF 20261216194923 (same sha256 as the copy here).
    ext("Submission to the MoHFW, Department of Health Research on the Draft National Health Research Policy 2026",
        "2026-07-27", "submissions", "Centre for Health Equity, Law & Policy",
        "https://www.c-help.org/post/submission-to-the-mhfw-department-of-health-research-on-the-draft-national-health-research-policy-2",
        id="2026-07-27-submission-national-health-research-policy-2026", authors=["Shivangi Rai", "Shweta Mohandas"], source="C-HELP",
        pdf=kept("/assets/writing/c-help/2026-07-27-submission-national-health-research-policy-2026/submission-draft-national-health-research-policy-2026.pdf")),
    cis("2023-12-22-comments-telecommunications-bill-2023", "submissions", pdf="cis-comments-to-telecommunications-bill-2023.pdf"),
    # CIS Statement in WIPO SCCR 43 (2023-03-28) is left out: the same statement is in
    # "WIPO SCCR 43: Notes from Days 1 to 3". Its old page redirects there (redirects/).
    cis("2022-02-27-comments-indea-2", "submissions", pdf="comments-on-indea-2-0.pdf"),
    cis("2022-02-14-comments-data-protection-bill-2021", "submissions", pdf="general-comments-data-protection-bill.pdf"),
    cis("2021-04-05-comments-influencer-advertising-guidelines", "submissions", pdf="influencers-guidelines-comments.pdf", date="2021-03-08"),
    cis("2020-12-30-inputs-npd-governance-framework", "submissions", pdf="cis-inputs-to-report-on-non-personal-data-governance-framework.pdf"),
    cis("2020-11-30-comments-depa", "submissions", pdf="depacomments1.pdf"),
    cis("2020-10-05-comments-ndhm-health-data-policy", "submissions", pdf="comments-to-national-digital-health-mission-health-data-management-policy-pdf.pdf"),
    cis("2020-02-12-comments-pdp-bill-2019", "submissions", pdf="cis-comments-pdp-bill-2019.pdf", date="2020-02-20",
        links=[{"label": "General Comments", "href": f("2020-02-12-comments-pdp-bill-2019", "cis-general-comments-to-the-pdp-bill-2019.pdf")},
               {"label": "Annotated Bill", "href": f("2020-02-12-comments-pdp-bill-2019", "annotated-ver-pdp-bill-2019.pdf")}]),
    cis("2018-07-28-comments-pdp-bill-2018", "submissions", pdf="comments-the-personal-data-protection-bill.pdf"),
    # Articles
    # The Pranava Institute, Unpacking Deceptive Design Research Series, 29 Sep 2023.
    # "©2023 by The Pranava Institute" and no open licence, so no copy on the site.
    # Wayback has the page (20260514135358).
    ext("Deceptive Design in Voice Interfaces: Impact on Inclusivity, Accessibility, and Privacy", "2023-09-29", "articles",
        "The Pranava Institute", "https://design.pranavainstitute.com/post/deceptive-design-in-voice-interfaces-impact-on-inclusivity-accessibility-and-privacy",
        id="2023-09-29-deceptive-design-voice-interfaces", authors=["Saumyaa Naidu", "Shweta Mohandas"]),
    cis("2023-07-10-health-data-policies-eu-and-india", "articles", pdf="web-page.pdf"),
    cis("2023-04-28-wipo-sccr-43-notes-day-1", "articles", title="WIPO SCCR 43: Notes from Days 1 to 3", date="2023-04-28",
        offline_url=f("2023-04-28-wipo-sccr-43-notes-day-1", "web-page.pdf"),
        links=[{"label": "Day 1", "href": f("2023-04-28-wipo-sccr-43-notes-day-1", "web-page.pdf")},
               {"label": "Day 2", "href": f("2023-04-27-wipo-sccr-43-notes-day-2", "web-page.pdf")},
               {"label": "Day 3", "href": f("2023-04-28-wipo-sccr-43-notes-day-3", "web-page.pdf")}]),
    # IJLT blog post. IJLT moved its blog from ijlt.in (Wayback 20250613232030) to the NLS Forum;
    # Wayback has the new page (20260617003936). The PDF is the CIS repost.
    ext("Nothing to Kid About: Children's Data Under the New Data Protection Bill", "2022-03-06", "articles",
        "Indian Journal of Law and Technology", "https://forum.nls.ac.in/ijlt-blog-post/nothing-to-kid-about-childrens-data-under-the-new-data-protection-bill/",
        co=["Anamika Kundu"], pdf=f("2022-03-06-childrens-data-ijlt", "web-page.pdf"), archive="2022-03-06-childrens-data-ijlt"),
    ext("Finding Needles in Haystacks: Discussing the Role of Automated Filtering in the New Indian Intermediary Liability Rules",
        "2021-07-29", "articles", "CiTiP Blog, KU Leuven", "https://www.law.kuleuven.be/citip/blog/finding-needles-in-haystacks/",
        id="2021-07-29-finding-needles-in-haystacks", authors=["Shweta Mohandas", "Torsha Sarkar"]),
    ext("Your Phone Number is Not Only Yours", "2021-01-01", "articles", "The Glass Room, Tactical Tech",
        "https://theglassroom.org/en/capsule-1-0/exhibits/your-phone-number-is-not-only-yours/",
        id="2021-01-01-your-phone-number-is-not-only-yours", authors=["Shweta Mohandas", "Saumyaa Naidu"], precision="year",
        source="The Glass Room", credit="Conceptualisation and research by"),
    cis("2020-12-31-workplace-surveillance-in-india", "articles", pdf="web-page.pdf"),
    ext("Separating The Wheat From The Chaff: The Use Of AI In Content Moderation", "2020-09-07", "articles",
        "RGNUL Student Research Review", "https://www.rsrr.in/post/separating-the-wheat-from-the-chaff-the-use-of-ai-in-content-moderation",
        id="2020-09-07-ai-in-content-moderation", authors=["Shweta Mohandas", "Torsha Sarkar"]),
    cis("2019-10-09-ai-for-good-unbox-workshop", "articles", pdf="web-page.pdf"),
    cis("2018-03-11-ai-ml-and-cyber-security-in-india", "articles", pdf="web-page.pdf"),
    # Opinion pieces (title links to the outlet; PDF is the CIS repost)
    ext("CoWIN Breach: What Makes India's Health Data an Easy Target for Bad Actors?", "2023-06-19", "opinion", "The Quint",
        "https://www.thequint.com/opinion/cowin-data-breach-health-sensitive-details-policies-solution", co=["Pallavi Bedi"],
        pdf=f("2023-06-19-cowin-breach-the-quint", "web-page.pdf"), archive="2023-06-19-cowin-breach-the-quint"),
    ext("The Data Protection Bill 2021: A Missed Health Opportunity", "2022-02-22", "opinion", "MediaNama",
        "https://www.medianama.com/2022/02/223-data-protection-bill-health-data-unique-id/",
        id="2022-02-22-data-protection-bill-2021-missed-health-opportunity", authors=["Shweta Mohandas", "Pallavi Bedi"]),
    ext("Personal Data Protection Bill must examine data collection practices that emerged during pandemic", "2021-11-29", "opinion",
        "News9", "https://web.archive.org/web/20230606125840/https://www.news9live.com/technology/personal-data-protection-bill-must-examine-data-collection-practices-that-emerged-during-pandemic-137031",
        co=["Anamika Kundu"], pdf=f("2022-03-30-pdp-bill-pandemic-news9", "web-page.pdf"), archive="2022-03-30-pdp-bill-pandemic-news9"),
    ext("In India, Privacy Policies of Fintech Companies Pay Lip Service to User Rights", "2019-07-30", "opinion", "The Wire",
        "https://thewire.in/tech/india-fintech-data-privacy", pdf=f("2019-07-30-fintech-privacy-policies-the-wire", "web-page.pdf"),
        archive="2019-07-30-fintech-privacy-policies-the-wire"),
    ext("The DNA Bill has a sequence of problems that need to be resolved", "2019-01-14", "opinion", "Newslaundry",
        "https://www.newslaundry.com/2019/01/14/the-dna-bill-has-a-sequence-of-problems-that-need-to-be-resolved",
        co=["Elonnai Hickok"], pdf=f("2019-01-14-dna-bill-newslaundry", "web-page.pdf"), archive="2019-01-14-dna-bill-newslaundry"),
    ext("Is the new 'interception' order old wine in a new bottle?", "2018-12-27", "opinion", "Newslaundry",
        "https://www.newslaundry.com/2018/12/27/is-the-new-interception-order-old-wine-in-a-new-bottle",
        co=["Elonnai Hickok", "Vipul Kharbanda", "Pranav M. Bidare"],
        pdf=f("2018-12-27-interception-order-newslaundry", "web-page.pdf"), archive="2018-12-27-interception-order-newslaundry"),
    ext("The Compulsive Patent Hoarding Disorder", "2017-03-24", "opinion", "The Hindu",
        "https://www.thehindu.com/opinion/op-ed/the-compulsive-patent-hoarding-disorder/article62113454.ece",
        id="2017-03-24-compulsive-patent-hoarding-disorder", authors=["Feroz Ali", "Shweta Mohandas"]),
]
# AI task force: CIS page attaches a PDF; pick it
tf = arch["2018-06-27-ai-task-force-report"]
pdfs = [x["file"] for x in tf["files"] if not x["file"].endswith("web-page.pdf")]
for it in items:
    if it.get("archive") == "2018-06-27-ai-task-force-report":
        it["url"] = pdfs[0]
covered = {it.get("archive") for it in items} | {l["href"].split("/")[4] for it in items for l in it.get("links", []) if l["href"].startswith("/assets/writing/cis/")}
missing = [k for k in arch if k not in covered]
print("archive works not linked:", missing)

# Typographic punctuation and consistent names for display.
import re


def smart(t):
    t = re.sub(r"\s+-\s+", " \u2013 ", t)  # spaced hyphen used as a dash -> en dash
    t = re.sub(r"(\w)'(\w)", "\\1\u2019\\2", t)  # apostrophes
    t = re.sub(r"'([^']+)'", "\u2018\\1\u2019", t)  # single quotes
    t = re.sub(r'"([^"]+)"', "\u201c\\1\u201d", t)  # double quotes
    return t


# Shown under Selected Writing on the homepage; chosen by Shweta (December 2026).
FEATURED = {
    "Submission to the MoHFW, Department of Health Research on the Draft National Health Research Policy 2026",
    "Cost or Benefit? The Impact of AI on the Work of Medical Practitioners",
    "AI for Healthcare: Understanding Data Supply Chain and Auditability in India",
}
found = set()
for it in items:
    if it["title"] in FEATURED:
        it["featured"] = True
        found.add(it["title"])
    it["title"] = smart(it["title"])
    if it.get("with"):
        it["with"] = it["with"].replace("Pranav M Bidare", "Pranav M. Bidare")
assert found == FEATURED, FEATURED - found
json.dump(items, open(os.path.join(REPO, "_data", "writing.json"), "w"), indent=1, ensure_ascii=False)
print(len(items), "entries;", {s: sum(1 for i in items if i["section"] == s) for s in ("reports", "submissions", "articles", "opinion")})
