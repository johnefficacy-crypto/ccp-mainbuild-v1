#!/usr/bin/env node
'use strict';
// SEO-1: runs after `react-scripts build` (see package.json "build").
//
//   * writes build/sitemap.xml from the public route list
//     (src/shared/seo/publicPages.json — the same list the page titles use,
//     so the sitemap cannot drift from the routes);
//   * when REACT_APP_SITE_URL is set, rewrites the fallback domain in
//     build/index.html (og:url, og:image, twitter:image) and build/robots.txt
//     (the Sitemap line).
//
// Usage: node scripts/generate-seo.js [buildDir]
const fs = require('fs');
const path = require('path');

const config = require('../src/shared/seo/publicPages.json');

function siteUrl(env = process.env) {
  const raw = (env.REACT_APP_SITE_URL || '').trim() || config.defaultSiteUrl;
  const url = raw.replace(/\/+$/, '');
  if (!/^https?:\/\/[^/\s]+$/.test(url)) {
    throw new Error(`REACT_APP_SITE_URL must be an origin like https://example.com (got "${raw}")`);
  }
  return url;
}

function sitemapPaths() {
  const paths = config.pages.filter((p) => p.sitemap).map((p) => p.path);
  const bad = paths.filter((p) => p.includes(':') || p.startsWith('/app') || p.startsWith('/admin'));
  if (bad.length) throw new Error(`not listable in a sitemap: ${bad.join(', ')}`);
  return paths;
}

function escapeXml(text) {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function buildSitemap(base) {
  const urls = sitemapPaths()
    .map((p) => `  <url><loc>${escapeXml(base + p)}</loc></url>`)
    .join('\n');
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`;
}

function rewriteDomain(file, base) {
  if (!fs.existsSync(file)) throw new Error(`missing ${file} — run react-scripts build first`);
  const before = fs.readFileSync(file, 'utf8');
  const after = before.split(config.defaultSiteUrl).join(base);
  if (after !== before) fs.writeFileSync(file, after);
}

function run(buildDir, env = process.env) {
  const base = siteUrl(env);
  rewriteDomain(path.join(buildDir, 'index.html'), base);
  rewriteDomain(path.join(buildDir, 'robots.txt'), base);
  fs.writeFileSync(path.join(buildDir, 'sitemap.xml'), buildSitemap(base));
  return { base, paths: sitemapPaths() };
}

module.exports = { siteUrl, sitemapPaths, buildSitemap, run };

if (require.main === module) {
  const buildDir = path.resolve(process.argv[2] || path.join(__dirname, '..', 'build'));
  const { base, paths } = run(buildDir);
  console.log(`SEO-1: wrote sitemap.xml (${paths.length} URLs) for ${base}`);
}
