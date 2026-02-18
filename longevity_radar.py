#!/usr/bin/env python3
"""
longevity-radar — Track longevity/aging research from the terminal.

Searches ClinicalTrials.gov, PubMed, and curated company data to give you
a quick overview of what's happening in the longevity space.

Pure Python 3 stdlib — no pip installs needed.
"""

import argparse
import json
import ssl
import sys
import textwrap
import urllib.error
import urllib.request
from datetime import datetime

# ── ANSI colours ────────────────────────────────────────────────────────────

class C:
    """Terminal colour helpers (auto-disabled when stdout isn't a tty)."""
    _ok = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    BOLD   = "\033[1m"   if _ok else ""
    DIM    = "\033[2m"   if _ok else ""
    RED    = "\033[91m"  if _ok else ""
    GREEN  = "\033[92m"  if _ok else ""
    YELLOW = "\033[93m"  if _ok else ""
    BLUE   = "\033[94m"  if _ok else ""
    CYAN   = "\033[96m"  if _ok else ""
    RESET  = "\033[0m"   if _ok else ""

def _header(title: str) -> str:
    bar = "═" * 60
    return f"\n{C.CYAN}{C.BOLD}{bar}\n  {title}\n{bar}{C.RESET}\n"

def _wrap(text: str, width: int = 76, indent: int = 4) -> str:
    prefix = " " * indent
    return textwrap.fill(text, width=width, initial_indent=prefix,
                         subsequent_indent=prefix)

# ── HTTP helper ─────────────────────────────────────────────────────────────

def _make_ssl_ctx() -> ssl.SSLContext:
    """Create an SSL context that works with NCBI/NIH servers."""
    ctx = ssl.create_default_context()
    # Some Python builds have trouble with certain server TLS configs;
    # fall back to a more permissive setup when needed.
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx

_SSL_CTX = _make_ssl_ctx()

def _fetch_json(url: str, timeout: int = 20) -> dict:
    """GET *url* and return parsed JSON. Raises on network/parse errors."""
    req = urllib.request.Request(url, headers={"User-Agent": "longevity-radar/1.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as resp:
        return json.loads(resp.read().decode("utf-8"))

def _fetch_xml_text(url: str, timeout: int = 20) -> str:
    """GET *url* and return raw text (for PubMed XML)."""
    req = urllib.request.Request(url, headers={"User-Agent": "longevity-radar/1.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as resp:
        return resp.read().decode("utf-8")

# ── ClinicalTrials.gov ──────────────────────────────────────────────────────

TRIALS_URL = (
    "https://clinicaltrials.gov/api/v2/studies"
    "?query.term=aging+OR+longevity+OR+epigenetic+reprogramming"
    "+OR+senolytic+OR+anti-aging"
    "&filter.overallStatus=RECRUITING,NOT_YET_RECRUITING"
    "&pageSize=20"
)

def fetch_trials() -> list[dict]:
    """Return a list of trial dicts from ClinicalTrials.gov v2 API."""
    data = _fetch_json(TRIALS_URL)
    studies = data.get("studies", [])
    results = []
    for s in studies:
        proto = s.get("protocolSection", {})
        ident = proto.get("identificationModule", {})
        status_mod = proto.get("statusModule", {})
        design = proto.get("designModule", {})
        conditions_mod = proto.get("conditionsModule", {})
        results.append({
            "nctId": ident.get("nctId", "N/A"),
            "title": ident.get("briefTitle", "Untitled"),
            "status": status_mod.get("overallStatus", "Unknown"),
            "startDate": status_mod.get("startDateStruct", {}).get("date", "N/A"),
            "phases": (design.get("phases") or ["N/A"]),
            "conditions": (conditions_mod.get("conditions") or []),
        })
    return results

def print_trials(trials: list[dict]) -> None:
    print(_header("🧬  Active Longevity / Aging Clinical Trials"))
    if not trials:
        print(f"  {C.YELLOW}No trials found.{C.RESET}")
        return
    for i, t in enumerate(trials, 1):
        phase = ", ".join(t["phases"])
        conds = ", ".join(t["conditions"][:3]) or "—"
        print(f"  {C.BOLD}{C.GREEN}{i:>2}. {t['title']}{C.RESET}")
        print(f"      {C.DIM}NCT: {t['nctId']}  |  Status: {t['status']}  |  "
              f"Phase: {phase}  |  Start: {t['startDate']}{C.RESET}")
        print(f"      Conditions: {conds}")
        print(f"      {C.BLUE}https://clinicaltrials.gov/study/{t['nctId']}{C.RESET}")
        print()

# ── PubMed ───────────────────────────────────────────────────────────────────

PUBMED_SEARCH_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    "?db=pubmed&term=(aging+OR+longevity+OR+epigenetic+reprogramming"
    "+OR+senolytic+OR+anti-aging)+AND+(%22last+90+days%22[dp])"
    "&retmax=10&sort=date&retmode=json"
)

PUBMED_SUMMARY_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    "?db=pubmed&retmode=json&id={ids}"
)

def fetch_papers() -> list[dict]:
    """Search PubMed and return summary dicts for the top results."""
    search = _fetch_json(PUBMED_SEARCH_URL)
    id_list = search.get("esearchresult", {}).get("idlist", [])
    if not id_list:
        return []
    ids_str = ",".join(id_list)
    summary = _fetch_json(PUBMED_SUMMARY_URL.format(ids=ids_str))
    result_block = summary.get("result", {})
    papers = []
    for pmid in id_list:
        info = result_block.get(pmid, {})
        authors_list = info.get("authors", [])
        first_author = authors_list[0]["name"] if authors_list else "Unknown"
        papers.append({
            "pmid": pmid,
            "title": info.get("title", "Untitled"),
            "source": info.get("source", ""),
            "pubdate": info.get("pubdate", "N/A"),
            "firstAuthor": first_author,
            "authorCount": len(authors_list),
        })
    return papers

def print_papers(papers: list[dict]) -> None:
    print(_header("📚  Recent Longevity / Aging Research Papers"))
    if not papers:
        print(f"  {C.YELLOW}No papers found.{C.RESET}")
        return
    for i, p in enumerate(papers, 1):
        et_al = f" et al. ({p['authorCount']})" if p["authorCount"] > 1 else ""
        print(f"  {C.BOLD}{C.GREEN}{i:>2}. {p['title']}{C.RESET}")
        print(f"      {C.DIM}{p['firstAuthor']}{et_al}  |  "
              f"{p['source']}  |  {p['pubdate']}{C.RESET}")
        print(f"      {C.BLUE}https://pubmed.ncbi.nlm.nih.gov/{p['pmid']}/{C.RESET}")
        print()

# ── Curated companies ────────────────────────────────────────────────────────

COMPANIES = [
    {
        "name": "Altos Labs",
        "hq": "San Diego, CA",
        "founded": 2022,
        "focus": "Cellular rejuvenation via epigenetic reprogramming (Yamanaka factors).",
        "funding": "$3B+ (backed by Yuri Milner, Jeff Bezos)",
        "status": "Pre-clinical; massive hiring of top scientists globally.",
        "url": "https://altoslabs.com",
    },
    {
        "name": "Retro Biosciences",
        "hq": "Redwood City, CA",
        "founded": 2021,
        "focus": "Partial reprogramming, autophagy, plasma-inspired therapeutics.",
        "funding": "$180M (Sam Altman–backed)",
        "status": "Early-stage research; building longevity platform.",
        "url": "https://retro.bio",
    },
    {
        "name": "NewLimit",
        "hq": "San Francisco, CA",
        "founded": 2022,
        "focus": "Epigenetic reprogramming to treat age-related diseases.",
        "funding": "$110M+ (Coinbase co-founder Brian Armstrong)",
        "status": "Building computational + wet-lab reprogramming pipeline.",
        "url": "https://newlimit.com",
    },
    {
        "name": "Calico (Alphabet / Google)",
        "hq": "South San Francisco, CA",
        "founded": 2013,
        "focus": "Biology of aging and lifespan; drug discovery.",
        "funding": "Alphabet-funded ($1.5B+ with AbbVie partnership)",
        "status": "Active drug pipeline; multiple clinical partnerships.",
        "url": "https://calicolabs.com",
    },
    {
        "name": "Life Biosciences",
        "hq": "Boston, MA",
        "founded": 2017,
        "focus": "Multi-hallmark approach to aging (8 pathways).",
        "funding": "$100M+",
        "status": "Portfolio of subsidiary companies targeting individual hallmarks.",
        "url": "https://lifebiosciences.com",
    },
    {
        "name": "Unity Biotechnology",
        "hq": "South San Francisco, CA",
        "founded": 2011,
        "focus": "Senolytic medicines — clearing senescent cells.",
        "funding": "Public (NASDAQ: UBX)",
        "status": "Phase 2 trials for ophthalmology indications; pivoted from systemic senolytics.",
        "url": "https://unitybiotechnology.com",
    },
    {
        "name": "Rejuvenate Bio",
        "hq": "San Diego, CA",
        "founded": 2017,
        "focus": "Gene therapy for age-related diseases (George Church lab spin-out).",
        "funding": "$Undisclosed (Church lab connections)",
        "status": "Developing multi-gene therapy approaches; animal model results.",
        "url": "https://rejuvenatebio.com",
    },
]

def print_companies() -> None:
    print(_header("🏢  Key Longevity Companies"))
    for i, co in enumerate(COMPANIES, 1):
        print(f"  {C.BOLD}{C.GREEN}{i}. {co['name']}{C.RESET}  "
              f"{C.DIM}({co['hq']}, est. {co['founded']}){C.RESET}")
        print(_wrap(f"Focus: {co['focus']}"))
        print(_wrap(f"Funding: {co['funding']}"))
        print(_wrap(f"Status: {co['status']}"))
        print(f"    {C.BLUE}{co['url']}{C.RESET}")
        print()

# ── Brief (combined summary) ────────────────────────────────────────────────

def cmd_brief() -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"\n{C.BOLD}{C.CYAN}╔══════════════════════════════════════════════════════════════╗")
    print(f"║          🔬  LONGEVITY RADAR BRIEF  —  {now}         ║")
    print(f"╚══════════════════════════════════════════════════════════════╝{C.RESET}")

    # Trials
    try:
        trials = fetch_trials()
        print_trials(trials)
        trial_count = len(trials)
    except Exception as e:
        print(f"\n  {C.RED}⚠  Could not fetch trials: {e}{C.RESET}\n")
        trial_count = 0

    # Papers
    try:
        papers = fetch_papers()
        print_papers(papers)
        paper_count = len(papers)
    except Exception as e:
        print(f"\n  {C.RED}⚠  Could not fetch papers: {e}{C.RESET}\n")
        paper_count = 0

    # Companies
    print_companies()

    # Summary footer
    print(f"{C.CYAN}{'─' * 60}{C.RESET}")
    print(f"  {C.BOLD}Summary:{C.RESET} {trial_count} active trials · "
          f"{paper_count} recent papers · {len(COMPANIES)} tracked companies")
    print(f"{C.CYAN}{'─' * 60}{C.RESET}\n")

# ── CLI ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="longevity-radar",
        description="Track longevity & aging research from your terminal.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            examples:
              python3 longevity_radar.py trials      # active clinical trials
              python3 longevity_radar.py papers       # recent PubMed papers
              python3 longevity_radar.py companies    # key longevity companies
              python3 longevity_radar.py brief        # combined overview
        """),
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("trials",    help="Search ClinicalTrials.gov for active aging/longevity trials")
    sub.add_parser("papers",    help="Fetch recent aging/longevity papers from PubMed")
    sub.add_parser("companies", help="Show curated list of key longevity companies")
    sub.add_parser("brief",     help="Combined summary of trials, papers, and companies")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    try:
        if args.command == "trials":
            trials = fetch_trials()
            print_trials(trials)
        elif args.command == "papers":
            papers = fetch_papers()
            print_papers(papers)
        elif args.command == "companies":
            print_companies()
        elif args.command == "brief":
            cmd_brief()
    except urllib.error.URLError as e:
        print(f"\n  {C.RED}⚠  Network error: {e.reason}{C.RESET}", file=sys.stderr)
        print(f"  {C.DIM}Check your internet connection and try again.{C.RESET}",
              file=sys.stderr)
        sys.exit(1)
    except urllib.error.HTTPError as e:
        print(f"\n  {C.RED}⚠  HTTP {e.code}: {e.reason}{C.RESET}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"\n  {C.RED}⚠  Received invalid JSON from API.{C.RESET}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print(f"\n  {C.DIM}Interrupted.{C.RESET}")
        sys.exit(130)

if __name__ == "__main__":
    main()
