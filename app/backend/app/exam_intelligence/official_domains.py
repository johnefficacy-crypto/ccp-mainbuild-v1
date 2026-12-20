"""Official-domain allowlist for exam-cycle sources, and the single-operator
source check (CYC-1 L3, CYC-SINGLE-1).

This is the ONE place the allowlist lives. The cycle bulk import checks every
CSV source_url against it; the single-operator cycle review (bulk verify and
the CMS review endpoint) checks the cycle's stored source_url against it before
calling ``review_exam_cycle(..., p_review_mode => 'single_operator')``. The RPC
(migration 325) is the backstop for the https requirement only.

A Wayback copy of an official page (VC-D26, the rule ``scripts/fetch_sources.py``
applies) is checked by its original's host: ``source_host`` is the one parser
both checks use (EI-DATA-3-FIX1 F1-c).

Reads only; no writes.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

REVIEW_MODES = ("two_person", "single_operator")
SINGLE_OPERATOR_MIN_REASON = 20

# Keyed by conducting organization.
#
# Keyed by conducting organization. ``names`` are matched case-insensitively
# against ``organizations.name`` for the exam's ``conducting_organization_id``.
# A host is allowed when it equals a listed domain or is a subdomain of one.
# An exam whose organization is absent from this table fails closed.
OFFICIAL_DOMAINS: tuple[dict[str, tuple[str, ...]], ...] = (
    {"names": ("Union Public Service Commission", "UPSC"),
     "domains": ("upsc.gov.in",)},
    {"names": ("Staff Selection Commission", "SSC"),
     "domains": ("ssc.gov.in", "ssc.nic.in")},
    {"names": ("Institute of Banking Personnel Selection", "IBPS"),
     "domains": ("ibps.in",)},
    {"names": ("Reserve Bank of India", "RBI"),
     "domains": ("rbi.org.in", "opportunities.rbi.org.in")},
    {"names": ("Securities and Exchange Board of India", "SEBI"),
     "domains": ("sebi.gov.in",)},
    {"names": ("Pension Fund Regulatory and Development Authority", "PFRDA"),
     "domains": ("pfrda.org.in",)},
    {"names": ("International Financial Services Centres Authority", "IFSCA"),
     "domains": ("ifsca.gov.in",)},
    {"names": ("National Bank for Agriculture and Rural Development", "NABARD"),
     "domains": ("nabard.org",)},
    {"names": ("State Bank of India", "SBI"),
     "domains": ("sbi.co.in", "sbi.bank.in")},
    {"names": ("Life Insurance Corporation of India", "LIC"),
     "domains": ("licindia.in",)},
    {"names": ("Railway Recruitment Boards", "Railway Recruitment Board", "RRB"),
     "domains": (
         "rrbcdg.gov.in", "rrbahmedabad.gov.in", "rrbajmer.gov.in",
         "rrbald.gov.in", "rrbbnc.gov.in", "rrbbhopal.gov.in", "rrbbpl.nic.in",
         "rrbbbs.gov.in", "rrbbilaspur.gov.in", "rrbchennai.gov.in",
         "rrbgkp.gov.in", "rrbguwahati.gov.in", "rrbjammu.nic.in",
         "rrbkolkata.gov.in", "rrbmalda.gov.in", "rrbmumbai.gov.in",
         "rrbmuzaffarpur.gov.in", "rrbpatna.gov.in", "rrbranchi.gov.in",
         "rrbsecunderabad.gov.in", "rrbsecunderabad.nic.in",
         "rrbsiliguri.gov.in", "rrbthiruvananthapuram.gov.in",
         "rrbapply.gov.in", "indianrailways.gov.in",
     )},
    {"names": ("National Testing Agency", "NTA"),
     "domains": ("nta.ac.in", "nta.nic.in")},
    {"names": ("Central Board of Secondary Education", "CBSE"),
     "domains": ("cbse.gov.in", "ctet.nic.in")},
    # REG-ADD-2 (wave 5). KVS/NVS notices are served from the NIC S3WaaS CDN
    # that hosts kvsangathan.nic.in's uploads; only that exact CDN host is listed.
    {"names": ("Kendriya Vidyalaya Sangathan", "KVS"),
     "domains": ("kvsangathan.nic.in", "navodaya.gov.in", "cbse.gov.in",
                 "cdnbbsr.s3waas.gov.in")},
    {"names": ("High Court of Gujarat",),
     "domains": ("gujarathighcourt.nic.in", "hc-ojas.gujarat.gov.in")},
    {"names": ("Gujarat Public Service Commission", "GPSC"),
     "domains": ("gpsc.gujarat.gov.in", "gpsc-ojas.gujarat.gov.in")},
    {"names": ("State Examination Board, Gujarat", "State Examination Board"),
     "domains": ("sebexam.org",)},
    # REG-ADD-3.
    {"names": ("Maharashtra Public Service Commission", "MPSC"),
     "domains": ("mpsc.gov.in", "mpsconline.gov.in")},
)



def _norm(value: Any) -> str:
    return " ".join(str(value or "").split()).casefold()


def domains_for_organization(org_name: str | None) -> tuple[str, ...] | None:
    key = _norm(org_name)
    if not key:
        return None
    for entry in OFFICIAL_DOMAINS:
        if any(_norm(n) == key for n in entry["names"]):
            return entry["domains"]
    return None


def host_allowed(host: str, domains: tuple[str, ...]) -> bool:
    host = (host or "").lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in domains)


#: https://web.archive.org/web/<14-digit timestamp>[id_]/<http or https original URL>.
#: Any other web.archive.org form (http, a short or wildcard timestamp, if_/im_
#: modifiers, /save/, no /web/<ts>/ at all) is not a Wayback copy here.
_WAYBACK = re.compile(r"(?i:https://web\.archive\.org)/web/\d{14}(?:id_)?/(https?://.+)")


def wayback_original(url: Any) -> str | None:
    """The original URL of an accepted Wayback copy, else None."""
    m = _WAYBACK.fullmatch(str(url or "").strip())
    if m is None:
        return None
    try:
        return m.group(1) if urlsplit(m.group(1)).hostname else None
    except ValueError:
        return None


def source_host(url: Any) -> str:
    """The host a source_url is checked against the allowlist by: for an
    accepted Wayback copy its original's host, else the URL's own host
    (so any other web.archive.org URL is checked, and refused, as
    ``web.archive.org``). Lower-case; "" when there is none. The https
    requirement is on the URL as given and is checked by the caller."""
    target = wayback_original(url) or str(url or "").strip()
    try:
        return (urlsplit(target).hostname or "").lower()
    except ValueError:
        return ""


def single_operator_source_problem(source_url: Any, org_name: str | None) -> str | None:
    """Why a cycle's stored source_url does NOT qualify for single-operator
    verification, or None when it does: https, a host, and the host (for a
    Wayback copy, its original's host) on the official-domain allowlist for
    the exam's conducting organization."""
    url = str(source_url or "").strip()
    if not url:
        return "single_operator: the cycle has no source_url"
    parts = urlsplit(url)
    if parts.scheme.lower() != "https" or not parts.hostname:
        return f"single_operator: source_url '{url}' is not an https URL"
    domains = domains_for_organization(org_name)
    if domains is None:
        return f"single_operator: no official-domain allowlist for organization '{org_name}'"
    host = source_host(url)
    if not host_allowed(host, domains):
        return (f"single_operator: host '{host}' is not an official domain for "
                f"'{org_name}' (allowed: {', '.join(domains)})")
    return None


def single_operator_problem_for_cycle(supabase: Any, cycle: dict[str, Any]) -> str | None:
    """Look up the cycle's exam organization, then check its stored source_url."""
    exams = (supabase.table("exams").select("id, conducting_organization_id")
             .eq("id", str(cycle.get("exam_id"))).limit(1).execute().data) or []
    org_id = exams[0].get("conducting_organization_id") if exams else None
    if not org_id:
        return ("single_operator: the exam has no conducting organization; "
                "cannot check the official-domain allowlist")
    orgs = (supabase.table("organizations").select("id, name")
            .eq("id", str(org_id)).limit(1).execute().data) or []
    org_name = orgs[0].get("name") if orgs else None
    return single_operator_source_problem(cycle.get("source_url"), org_name)
