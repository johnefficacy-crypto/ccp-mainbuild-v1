"""Shared source strings and small helpers for the UPSC Prelims economy notes."""
from notes_lib import fig

N11 = "NCERT Class XI, Indian Economic Development"
N12MAC = "NCERT Class XII, Introductory Macroeconomics"
N12MIC = "NCERT Class XII, Introductory Microeconomics"
ES = "Economic Survey 2025-26, Ministry of Finance"
BUD = "Union Budget 2026-27 documents (Budget at a Glance; Medium-term Fiscal Policy Statement)"
RBIAR = "Reserve Bank of India, Annual Report 2025-26"
RBIACT = "Reserve Bank of India Act, 1934"
BRACT = "Banking Regulation Act, 1949"
MOSPI = "Ministry of Statistics and Programme Implementation (NSO) press notes"
CONST = "Constitution of India"

SOON = "2027-03-31"   # stale_by for facts that move within months
HALF = "2027-06-15"   # six months from the drafting date


def F(key, claim, value, as_of, inst, stale_by=SOON, url=None):
    """fig() with a default near stale_by; argument order suits one-line calls."""
    assert len(value) <= 120, f"figure {key}: value is {len(value)} chars (max 120)"
    return fig(key, claim, value, as_of=as_of, stale_by=stale_by, inst=inst, url=url)


def pending_code():
    """Standing flag (authoring guide section 5), copied verbatim from the kit pattern. Figure key smc-status."""
    from notes_lib import S, P, FIG
    return S("pending-code", "Pending change: Securities Markets Code, 2025",
        P("The **Securities Markets Code, 2025** was introduced in Parliament on **18 December 2025**; the Standing Committee reported on it on **23 July 2026**. It would replace the **SEBI Act, 1992**, the **Securities Contracts (Regulation) Act, 1956** and the **Depositories Act, 1996** with one law. It is **not enacted** as of December 2026, so the section numbers in this note are still the law. If it is enacted, the rules will be renumbered; check which law is in force on your exam date."),
        FIG(fig("smc-status", "Status of the Securities Markets Code, 2025", "Introduced 18 December 2025; Standing Committee report 23 July 2026; not enacted", as_of="2026-12-13", stale_by="2027-03-31", inst="Parliament of India / Ministry of Finance")))
