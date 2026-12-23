"""VERIFY-1: the parsing helpers of scripts/ops/verify_golive.py.

No network. The live half of the script only sends GET/HEAD/OPTIONS; that rule
is pinned here too.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "ops" / "verify_golive.py"
spec = importlib.util.spec_from_file_location("verify_golive", SCRIPT)
vg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = vg  # dataclasses look the module up by name
spec.loader.exec_module(vg)


def _jwt(payload: dict) -> str:
    def enc(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")

    return f"{enc({'alg': 'HS256', 'typ': 'JWT'})}.{enc(payload)}.{'s' * 43}"


SERVICE = _jwt({"iss": "supabase", "ref": "abcdefghijklmnop", "role": "service_role", "iat": 1, "exp": 2})
ANON = _jwt({"iss": "supabase", "ref": "abcdefghijklmnop", "role": "anon", "iat": 1, "exp": 2})


# ── JWT role decode ───────────────────────────────────────────────────────────


def test_jwt_role_reads_the_payload():
    assert vg.jwt_role(SERVICE) == "service_role"
    assert vg.jwt_role(ANON) == "anon"


@pytest.mark.parametrize("junk", ["", "a.b.c", "eyJhbGciOi.not-base64-json.sig", "one.two", None])
def test_jwt_role_is_none_for_non_tokens(junk):
    assert vg.jwt_role(junk) is None


def test_find_jwts_pulls_tokens_out_of_minified_js():
    js = f'const a="{ANON}",b=createClient(u,a);var x="eyJub3QiOiJhIGp3dCJ9"'
    assert vg.find_jwts(js) == [ANON]


# ── bundle secret scan ────────────────────────────────────────────────────────


def test_a_service_role_jwt_is_a_secret_and_an_anon_key_is_expected():
    found = vg.scan_secrets(f'k="{SERVICE}";a="{ANON}"')
    assert len(found["secrets"]) == 1 and "role=service_role" in found["secrets"][0]
    assert len(found["expected"]) == 1 and "role=anon" in found["expected"][0]


def test_secret_values_never_appear_in_the_scan_output():
    text = "\n".join([
        SERVICE, ANON, "sk_live_" + "A1b2C3d4E5f6G7h8", "sk-ant-" + "api03-abcdefghijklmnopqrstu",
        "re_" + "AbCdEfGh_" + "1234567890abcdefghij", "sb_secret_" + "abcdefghijklmnopqrstuvwx",
        "-----BEGIN RSA PRIVATE KEY-----",
    ])
    found = vg.scan_secrets(text)
    out = json.dumps(found)
    assert len(found["secrets"]) == 6
    for secret in (SERVICE, ANON, "A1b2C3d4E5f6G7h8", "abcdefghijklmnopqrstu", "1234567890abcdefghij"):
        assert secret not in out


def test_public_key_ids_are_expected_not_secrets():
    found = vg.scan_secrets('key:"rzp_live_AbCdEfGh123456",pk:"sb_publishable_abcdefghijklmnopqrst"')
    assert found["secrets"] == []
    assert len(found["expected"]) == 2


def test_a_variable_name_alone_is_reported_as_a_name():
    found = vg.scan_secrets('"Set RESEND_API_KEY and ANTHROPIC_API_KEY on the server"')
    assert found["secrets"] == []
    assert any("RESEND" in n for n in found["names"]) and any("ANTHROPIC" in n for n in found["names"])


def test_clean_text_finds_nothing():
    assert vg.scan_secrets("function a(){return 1}") == {"secrets": [], "expected": [], "names": []}


# ── Turnstile ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("key", ["1x00000000000000000000AA", "2x00000000000000000000AB", "3x00000000000000000000FF"])
def test_cloudflare_test_keys_are_recognised(key):
    assert vg.is_turnstile_test_key(key)
    assert vg.find_turnstile_keys(f'sitekey:"{key}"') == [key]


def test_a_real_site_key_is_found_and_is_not_a_test_key():
    key = "0x4AAAAAAABBBBccccDDDDee"
    assert vg.find_turnstile_keys(f'TURNSTILE_SITE_KEY:"{key}",x:1') == [key]
    assert not vg.is_turnstile_test_key(key)


def test_no_site_key_in_a_bundle():
    assert vg.find_turnstile_keys("var a=0x4A;let b='1x000AA'") == []


# ── headers ───────────────────────────────────────────────────────────────────

FULL = {
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Content-Type-Options": "nosniff",
}


def test_all_five_headers_enforced_is_a_pass():
    parsed = vg.parse_security_headers(FULL)
    assert parsed["csp_mode"] == "enforced" and parsed["frame_ancestors"] == "'none'"
    assert vg.security_header_verdict(parsed) == (vg.PASS, [])


def test_header_names_are_case_insensitive():
    parsed = vg.parse_security_headers({k.lower(): v for k, v in FULL.items()})
    assert parsed["hsts"] and parsed["x_content_type_options"] == "nosniff"


def test_report_only_csp_is_partly():
    headers = dict(FULL)
    headers["Content-Security-Policy-Report-Only"] = headers.pop("Content-Security-Policy")
    parsed = vg.parse_security_headers(headers)
    assert parsed["csp_mode"] == "report-only"
    assert parsed["frame_ancestors_enforced"] is False
    assert vg.security_header_verdict(parsed) == (vg.PARTLY, ["CSP is report-only"])


def test_an_api_is_not_marked_down_for_having_no_csp():
    headers = {k: v for k, v in FULL.items() if k != "Content-Security-Policy"}
    parsed = vg.parse_security_headers(headers)
    assert vg.security_header_verdict(parsed, html=False) == (vg.PASS, [])
    assert vg.security_header_verdict(parsed, html=True)[0] == vg.PARTLY


def test_most_headers_missing_is_a_fail():
    verdict, missing = vg.security_header_verdict(vg.parse_security_headers({"X-Frame-Options": "DENY"}))
    assert verdict == vg.FAIL and "HSTS" in missing


def test_cors_allows_only_an_exact_echo_or_a_wildcard():
    assert vg.cors_allows({"access-control-allow-origin": "https://a.example"}, "https://a.example")
    assert vg.cors_allows({"Access-Control-Allow-Origin": "*"}, "https://evil.example")
    assert not vg.cors_allows({"access-control-allow-origin": "https://a.example"}, "https://evil.example")
    assert not vg.cors_allows({}, "https://evil.example")


def test_cache_control_rules():
    assert vg.cache_control_verdict("public, max-age=31536000, immutable", "asset")
    assert not vg.cache_control_verdict("public, max-age=3600", "asset")
    assert not vg.cache_control_verdict(None, "asset")
    assert vg.cache_control_verdict("no-cache", "html")
    assert vg.cache_control_verdict("public, max-age=0, must-revalidate", "html")
    assert not vg.cache_control_verdict("public, max-age=31536000", "html")


# ── HTML, sitemap, records ────────────────────────────────────────────────────

HTML = """<!doctype html><html><head>
<title> Career Copilot </title>
<meta name="description" content="Find exams you can apply for.">
<meta property="og:title" content="Career Copilot"><meta property="og:image" content="/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.json"><link rel="stylesheet" href="/static/css/main.abc.css">
<script defer src="/static/js/main.123.js"></script></head>
<body><img src="/a.png" loading="lazy" width="10"><img src="/b.png"></body></html>"""


def test_parse_page_reads_head_tags_assets_and_images():
    page = vg.parse_page(HTML)
    assert page["title"] == "Career Copilot"
    assert page["description"].startswith("Find exams")
    assert page["og"] == {"og:title": "Career Copilot", "og:image": "/og-image.png"}
    assert page["twitter"] == {"twitter:card": "summary_large_image"}
    assert page["scripts"] == ["/static/js/main.123.js"]
    assert page["styles"] == ["/static/css/main.abc.css"]
    assert page["icons"] == ["/favicon.ico", "/apple-touch-icon.png"]
    assert page["manifest"] == "/manifest.json"
    assert [i["loading"] for i in page["images"]] == ["lazy", ""]


def test_sitemap_urls_are_counted():
    xml = "<urlset><url><loc>https://x.example/</loc></url><url><loc> https://x.example/help </loc></url></urlset>"
    assert vg.count_sitemap_urls(xml) == 2
    assert vg.sitemap_urls(xml) == ["https://x.example/", "https://x.example/help"]
    assert vg.count_sitemap_urls("<!doctype html><html></html>") == 0


def test_sample_looking_records_are_counted_not_listed():
    payload = {"items": [{"title": "test blog 1"}, {"name": "SSC CGL 2026"}, {"name": "Demo exam"}, {"name": "Latest notice"}]}
    assert vg.count_sample_records(payload) == (4, 2)
    assert vg.count_sample_records({"spaces": []}) == (0, 0)
    assert vg.count_sample_records("nope") == (0, 0)


def test_sentry_dsn_is_found_and_its_key_is_redacted():
    dsn = "https://0123456789abcdef0123456789abcdef@o123.ingest.us.sentry.io/4500"
    assert vg.find_sentry_dsns(f'dsn:"{dsn}"') == [dsn]
    assert "0123456789abcdef" not in vg.redact_dsn(dsn)


def test_redact_keeps_only_a_prefix():
    assert vg.redact("abcdefghijklmnop") == "abcdef…(16 chars)"
    assert "abc" not in vg.redact("abc")


# ── the script is read-only ───────────────────────────────────────────────────


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_the_client_refuses_every_write_method(method):
    http = vg.Http()
    try:
        with pytest.raises(RuntimeError, match="read-only"):
            http.request(method, "https://example.invalid/")
        assert http.count == 0
    finally:
        http.close()


def test_the_source_never_names_a_write_call():
    source = SCRIPT.read_text(encoding="utf-8")
    for call in (".post(", ".put(", ".patch(", ".delete("):
        assert call not in source


def test_the_report_has_fails_first_and_never_the_token():
    run = vg.Run("https://f.example", "https://a.example", "tok-secret-value", "", "resend", 10, True)
    checks = [vg.Check("T-X-1", "One", vg.PASS, ["ok | piped"]),
              vg.Check("T-X-2", "Two", vg.FAIL, ["broken"], fix="Fix it.", john=["Look in Render."])]
    text = vg.render_report(run, checks, "2026-01-01 00:00 UTC")
    run.http.close()
    assert text.index("## Fails first") < text.index("## Results")
    assert "**T-X-2 Two**: broken. Suggested fix: Fix it." in text
    assert "ok \\| piped" in text
    assert "- T-X-2: Look in Render." in text
    assert "1 Pass, 1 Fail, 0 Partly, 0 Blocked" in text
    assert "tok-secret-value" not in text and "Learner token: provided" in text
