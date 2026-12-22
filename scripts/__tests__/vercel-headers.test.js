'use strict';
// SEC-HDR-1: pins app/frontend/vercel.json — the security headers, the cache
// rules, the SPA rewrite, and that the CSP is report-only.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const FILE = path.join(__dirname, '..', '..', 'app', 'frontend', 'vercel.json');
const config = JSON.parse(fs.readFileSync(FILE, 'utf8'));

// Vercel sources are path-to-regexp patterns; the ones used here are plain
// regex groups, so anchoring them is enough to evaluate a path.
const matches = (source, pathname) => new RegExp(`^${source}$`).test(pathname);

function headersFor(pathname) {
  const out = {};
  for (const rule of config.headers) {
    if (!matches(rule.source, pathname)) continue;
    for (const { key, value } of rule.headers) {
      assert.ok(!(key in out), `${key} is set by two rules for ${pathname}`);
      out[key] = value;
    }
  }
  return out;
}

const SECURITY = {
  'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'X-Frame-Options': 'DENY',
  'Permissions-Policy':
    'camera=(), microphone=(), geolocation=(), payment=(self "https://checkout.razorpay.com")',
};

function cspDirectives() {
  const raw = headersFor('/')['Content-Security-Policy-Report-Only'];
  assert.ok(raw, 'report-only CSP is missing');
  return Object.fromEntries(
    raw.split(';').map((part) => {
      const [name, ...sources] = part.trim().split(/\s+/);
      return [name, sources];
    }),
  );
}

test('security headers are on every path with the locked values', () => {
  for (const p of ['/', '/index.html', '/app/study/home', '/static/js/main.abc123.js', '/asset-manifest.json']) {
    const got = headersFor(p);
    for (const [key, value] of Object.entries(SECURITY)) assert.equal(got[key], value, `${key} on ${p}`);
  }
});

test('hashed static assets are immutable for a year', () => {
  for (const p of ['/static/js/main.abc123.js', '/static/css/main.abc123.css', '/static/media/font.abc123.woff2']) {
    assert.equal(headersFor(p)['Cache-Control'], 'public, max-age=31536000, immutable');
  }
});

test('index.html and SPA routes are no-cache', () => {
  for (const p of ['/', '/index.html', '/login', '/app/study/home', '/auth/callback', '/asset-manifest.json']) {
    assert.equal(headersFor(p)['Cache-Control'], 'no-cache', p);
  }
});

test('SPA routes rewrite to index.html; a missing static asset does not', () => {
  const rewritten = (p) => config.rewrites.find((r) => matches(r.source, p))?.destination;
  for (const p of ['/login', '/app/study/home', '/auth/callback', '/pricing']) {
    assert.equal(rewritten(p), '/index.html', p);
  }
  // Otherwise a stale chunk URL would be answered with HTML and cached as immutable.
  assert.equal(rewritten('/static/js/gone.abc123.chunk.js'), undefined);
});

test('CSP is report-only; no enforcing CSP is set anywhere', () => {
  for (const rule of config.headers) {
    for (const { key } of rule.headers) assert.notEqual(key.toLowerCase(), 'content-security-policy');
  }
  assert.ok(headersFor('/')['Content-Security-Policy-Report-Only']);
});

test('CSP directives match the SEC-HDR-1 origin inventory', () => {
  const csp = cspDirectives();
  assert.deepEqual(csp['default-src'], ["'self'"]);
  assert.deepEqual(csp['script-src'], ["'self'", 'https://checkout.razorpay.com', 'https://challenges.cloudflare.com']);
  assert.deepEqual(csp['frame-ancestors'], ["'none'"]);
  assert.deepEqual(csp['object-src'], ["'none'"]);
  assert.deepEqual(csp['base-uri'], ["'self'"]);
  for (const origin of ['https://ccp-api-demo.onrender.com', 'https://ylfnbxyqiyiqvxtthhum.supabase.co']) {
    assert.ok(csp['connect-src'].includes(origin), `connect-src ${origin}`);
  }
  // CSP-FIX-1: Sentry sends straight to the DSN's ingest host (no tunnel).
  for (const origin of ['https://*.ingest.sentry.io', 'https://*.ingest.us.sentry.io', 'https://*.ingest.de.sentry.io']) {
    assert.ok(csp['connect-src'].includes(origin), `connect-src ${origin}`);
  }
  for (const origin of ['https://checkout.razorpay.com', 'https://api.razorpay.com', 'https://challenges.cloudflare.com']) {
    assert.ok(csp['frame-src'].includes(origin), `frame-src ${origin}`);
  }
  for (const origin of ['https://fonts.googleapis.com', 'https://api.fontshare.com']) {
    assert.ok(csp['style-src'].includes(origin), `style-src ${origin}`);
  }
  for (const origin of ['https://fonts.gstatic.com', 'https://cdn.fontshare.com']) {
    assert.ok(csp['font-src'].includes(origin), `font-src ${origin}`);
  }
});

test('scripts never get unsafe-inline, unsafe-eval or a wildcard', () => {
  const scripts = cspDirectives()['script-src'];
  for (const bad of ["'unsafe-inline'", "'unsafe-eval'", '*', 'https:', 'data:', 'blob:']) {
    assert.ok(!scripts.includes(bad), bad);
  }
});
