import { readFileSync } from 'node:fs';
import { LOGO_VIEWBOX, LOGO_BODY } from './logo.mjs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { SITE } from './content.mjs';

const here = dirname(fileURLToPath(import.meta.url));
// La hoja se dibuja con sitio/tools/make_sheet.py a partir de los datos reales y se incrusta en la página para que el CSS la pinte.
const SHEET = readFileSync(join(here, 'sheet.svg'), 'utf8');

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const json = (o) => JSON.stringify(o).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026');

const iconTheme = '<svg class="icon" aria-hidden="true" focusable="false" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 2a6 6 0 0 1 0 12z" fill="currentColor"/></svg>';
const iconMenu = '<svg class="icon" aria-hidden="true" focusable="false" viewBox="0 0 16 16"><path d="M2 4.5h12M2 8h12M2 11.5h12" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>';

const sw = (cls) => `<span class="sw ${cls}" aria-hidden="true"></span>`;

const logoSvg = () => `<svg class="logo" viewBox="${LOGO_VIEWBOX}" role="img" aria-label="TrochaHN" focusable="false">${LOGO_BODY}</svg>`;

export function renderPage(t, ctx) {
  const pageUrl = SITE.url + t.path;
  const enUrl = SITE.url + '/', esUrl = SITE.url + '/es/';
  const ogImg = ctx.hasOg ? `${SITE.url}/img/og-cover.png` : null;
  const dateLabel = new Intl.DateTimeFormat(t.lang, { month: 'long', year: 'numeric' }).format(ctx.date);
  const iso = ctx.date.toISOString().slice(0, 10);
  const L = t.lang;
  const sheet = SHEET.replace('{{SHEET_TITLE}}', esc(t.sheet.title)).replace('{{SHEET_DESC}}', esc(t.sheet.desc));

  const ld = {
    '@context': 'https://schema.org',
    '@graph': [
      { '@type': 'Organization', '@id': SITE.url + '/#org', name: SITE.name, url: SITE.url + '/', logo: { '@type': 'ImageObject', url: SITE.url + '/icon-512.png', width: 512, height: 512 }, email: SITE.email, description: t.footer.about, areaServed: { '@type': 'Country', name: 'Honduras' }, knowsAbout: t.lang === 'es' ? ['caminos rurales no pavimentados', 'mantenimiento vial municipal', 'sistemas de información geográfica', 'priorización multicriterio'] : ['unpaved rural roads', 'municipal road maintenance', 'geographic information systems', 'multi-criteria prioritisation'] },
      { '@type': 'WebSite', '@id': SITE.url + '/#website', url: SITE.url + '/', name: SITE.name, inLanguage: ['en', 'es'], publisher: { '@id': SITE.url + '/#org' } },
      { '@type': 'WebPage', '@id': pageUrl + '#webpage', url: pageUrl, name: t.meta.title, description: t.meta.description, inLanguage: L, isPartOf: { '@id': SITE.url + '/#website' }, about: { '@id': SITE.url + '/#org' }, dateModified: iso, ...(ogImg ? { primaryImageOfPage: { '@type': 'ImageObject', url: ogImg } } : {}) },
      { '@type': 'FAQPage', '@id': pageUrl + '#faq', inLanguage: L, mainEntity: t.faq.items.map((i) => ({ '@type': 'Question', name: i.q, acceptedAnswer: { '@type': 'Answer', text: i.a } })) }
    ]
  };

  const nav = t.nav.map((n) => `<li><a href="#${n.id}">${esc(n.label)}</a></li>`).join('') + `<li class="only-mobile"><a href="#connect">${esc(t.cta)}</a></li>`;

  const shot = (d) => {
    const base = `/img/app-${d.id}-${L}.webp`;
    return `<figure class="detail d-${d.id}" id="detail-${d.id}">
        <a class="shot" href="${base}" aria-label="${esc(t.ui.open)}: ${esc(d.title)}"><img src="${base}" width="1600" height="1000" loading="lazy" decoding="async" alt="${esc(d.alt)}"></a>
        <figcaption><span class="balloon" aria-hidden="true">${d.letter}</span><span class="cap"><strong>${esc(d.title)}.</strong> ${esc(d.text)}</span></figcaption>
      </figure>`;
  };

  const clip = (d) => `<figure class="detail d-clip" id="detail-clip">
        <div class="shot"><picture><source media="(prefers-reduced-motion: reduce)" srcset="/img/app-clip-${L}-poster.webp"><img src="/img/app-clip-${L}.webp" width="960" height="600" loading="lazy" decoding="async" alt="${esc(d.alt)}"></picture></div>
        <figcaption><span class="balloon" aria-hidden="true">${d.letter}</span><span class="cap"><strong>${esc(d.title)}.</strong> ${esc(d.text)}</span></figcaption>
      </figure>`;
  const [dMap, dCond, dSec, dPrio, dZone] = t.product.details;

  return `<!DOCTYPE html>
<html lang="${L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(t.meta.title)}</title>
<meta name="description" content="${esc(t.meta.description)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<link rel="canonical" href="${pageUrl}">
<link rel="alternate" hreflang="en" href="${enUrl}">
<link rel="alternate" hreflang="es" href="${esUrl}">
<link rel="alternate" hreflang="x-default" href="${enUrl}">
<meta name="theme-color" content="#f1efe6" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#161a17" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
${ctx.hasTouch ? '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n' : ''}<link rel="manifest" href="/manifest.webmanifest">
<meta property="og:type" content="website">
<meta property="og:site_name" content="${SITE.name}">
<meta property="og:title" content="${esc(t.meta.ogTitle)}">
<meta property="og:description" content="${esc(t.meta.ogDescription)}">
<meta property="og:url" content="${pageUrl}">
<meta property="og:locale" content="${t.locale}">
<meta property="og:locale:alternate" content="${L === 'en' ? 'es_HN' : 'en_US'}">
${ogImg ? `<meta property="og:image" content="${ogImg}">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n<meta property="og:image:alt" content="${esc(t.meta.ogImageAlt || t.sheet.title)}">\n` : ''}<meta name="twitter:card" content="${ogImg ? 'summary_large_image' : 'summary'}">
<meta name="twitter:title" content="${esc(t.meta.ogTitle)}">
<meta name="twitter:description" content="${esc(t.meta.ogDescription)}">
${ogImg ? `<meta name="twitter:image" content="${ogImg}">\n` : ''}<link rel="stylesheet" href="/assets/${ctx.assets.css}">
<script src="/assets/${ctx.assets.theme}"></script>
<script defer src="/assets/${ctx.assets.app}"></script>
<script type="application/ld+json">${json(ld)}</script>
</head>
<body>
<a class="skip" href="#main">${esc(t.ui.skip)}</a>

<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="${t.path}" aria-label="${esc(t.ui.home)}">${logoSvg()}</a>
    <nav id="site-nav" class="site-nav" aria-label="${esc(t.ui.mainNav)}"><ul>${nav}</ul></nav>
    <div class="bar-end">
      <a class="lang" href="${t.altPath}" hreflang="${t.altLang}" lang="${t.altLang}">${esc(t.altLabel)}</a>
      <button class="icon-btn" type="button" data-theme-toggle aria-label="${esc(t.ui.theme)}">${iconTheme}</button>
      <a class="btn btn-ink sm nav-cta" href="mailto:${SITE.email}">${esc(t.cta)}</a>
      <button id="nav-toggle" class="icon-btn menu-btn" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="${esc(t.ui.menu)}">${iconMenu}</button>
    </div>
  </div>
</header>

<main id="main">
  <section class="hero wrap" aria-labelledby="hero-title">
    <div class="plate">
      <h1 id="hero-title">${esc(t.hero.h1)}</h1>
      <p class="lead">${esc(t.hero.lead)}</p>
      <p class="actions"><a class="btn btn-ink" href="#support">${esc(t.hero.primary)}</a><a class="textlink" href="#notes">${esc(t.hero.secondary)}</a></p>
      <p class="plate-foot">${esc(t.hero.plateTitle)} · ${esc(t.footer.edition)} ${esc(dateLabel)}</p>
    </div>
    <figure class="hero-sheet">${sheet}
      <figcaption class="sheet-cap"><span class="fig">${esc(t.hero.figLabel)}</span><span class="cap-text">${esc(t.hero.caption)}</span><span class="cap-credit">${esc(t.hero.sources)}</span></figcaption>
    </figure>
    <aside class="hero-aside">
      <div class="legend">
        <p class="plate-title">${esc(t.hero.legendTitle)}</p>
        <ul>${t.hero.legend.map(([c, l]) => `<li>${sw(c)}<span>${esc(l)}</span></li>`).join('')}</ul>
      </div>
      <dl class="facts"><div class="facts-title">${esc(t.hero.factsTitle)}</div>${t.hero.facts.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>
    </aside>
  </section>

  <section id="origin" class="sec" aria-labelledby="h-origin">
    <div class="wrap prob origin">
      <h2 id="h-origin">${esc(t.origin.title)}</h2>
      <p class="thesis">${esc(t.origin.thesis)}</p>
      <div class="prose">${t.origin.paras.map((p) => `<p>${esc(p)}</p>`).join('')}</div>
      <div class="plate-box factors">
        <p class="plate-title">${esc(t.origin.boxTitle)}</p>
        <ul>${t.origin.factors.map(([k, s, l]) => `<li><span>${esc(k)}</span><span class="state ${s}">${esc(l)}</span></li>`).join('')}</ul>
        <p class="factors-note">${esc(t.origin.boxNote)}</p>
      </div>
      <p class="closing">${esc(t.origin.close)}</p>
    </div>
  </section>

  <section id="fit" class="sec" aria-labelledby="h-fit">
    <div class="wrap prob origin fit">
      <h2 id="h-fit">${esc(t.fit.title)}</h2>
      <p class="thesis">${esc(t.fit.thesis)}</p>
      <div class="prose">${t.fit.paras.map((p) => `<p>${esc(p)}</p>`).join('')}</div>
      <div class="plate-box factors fit-box">
        <p class="plate-title">${esc(t.fit.boxTitle)}</p>
        <ul>${t.fit.rows.map(([k, v]) => `<li><span>${esc(k)}</span><span class="fit-who">${esc(v)}</span></li>`).join('')}</ul>
        <p class="factors-note"><a href="${t.fit.sourceUrl}" rel="noopener">${esc(t.fit.source)}</a></p>
      </div>
    </div>
  </section>

  <section id="different" class="sec" aria-labelledby="h-different">
    <div class="wrap notes-wrap">
      <div class="notes-head"><h2 id="h-different">${esc(t.diff.title)}</h2><p class="sec-lead">${esc(t.diff.lead)}</p></div>
      <ol class="commits">
        ${t.diff.items.map((c) => `<li><span class="aim-title">${esc(c.title)}</span><span class="aim-text">${esc(c.text)}</span><span class="today"><span class="state ${c.status}">${esc(c.label)}</span><span class="today-text"><b>${esc(t.diff.todayLabel)}:</b> ${esc(c.today)}</span></span></li>`).join('\n        ')}
      </ol>
    </div>
    <div class="wrap"><p class="closing diff-close">${esc(t.diff.close)}</p></div>
  </section>

  <section id="aims" class="sec" aria-labelledby="h-aims">
    <div class="wrap">
      <h2 id="h-aims">${esc(t.aims.title)}</h2>
      <p class="sec-lead">${esc(t.aims.lead)}</p>
      <table class="ledger">
        <thead><tr><th scope="col">${esc(t.aims.head[0])}</th><th scope="col">${esc(t.aims.head[1])}</th></tr></thead>
        <tbody>${t.aims.items.map((a) => `<tr class="${a.status}"><th scope="row"><span class="aim-title">${esc(a.title)}</span><span class="aim-text">${esc(a.text)}</span></th><td><span class="state ${a.status}">${esc(a.label)}</span></td></tr>`).join('')}</tbody>
      </table>
    </div>
  </section>

  <section id="product" class="sec" aria-labelledby="h-product">
    <div class="wrap">
      <h2 id="h-product">${esc(t.product.title)}</h2>
      <p class="sec-lead">${esc(t.product.lead)}</p>
      <div class="details">
      ${shot(dMap)}
      ${shot(dPrio)}
      ${shot(dCond)}
      ${shot(dZone)}
      ${shot(dSec)}
      ${clip(t.product.clip)}
      </div>
      <p class="sheet-note">${esc(t.product.note)}</p>
    </div>
  </section>

  <section id="how" class="sec" aria-labelledby="h-how">
    <div class="wrap">
      <h2 id="h-how">${esc(t.how.title)}</h2>
      <p class="sec-lead">${esc(t.how.lead)}</p>
      <ol class="stations">
        ${t.how.steps.map((s) => `<li${s.tag ? ' class="open"' : ''}><span class="stn">${esc(s.station)}</span><h3>${esc(s.title)}${s.tag ? ` <span class="state notbuilt">${esc(s.tag)}</span>` : ''}</h3><p>${esc(s.text)}</p></li>`).join('\n        ')}
      </ol>
    </div>
  </section>

  <section id="notes" class="sec" aria-labelledby="h-notes">
    <div class="wrap notes-wrap">
      <div class="notes-head"><h2 id="h-notes">${esc(t.notes.title)}</h2><p class="sec-lead">${esc(t.notes.lead)}</p></div>
      <ol class="gnotes">
        ${t.notes.items.map((n) => `<li><p>${esc(n)}</p></li>`).join('\n        ')}
      </ol>
    </div>
  </section>

  <section id="roadmap" class="sec" aria-labelledby="h-roadmap">
    <div class="wrap">
      <h2 id="h-roadmap">${esc(t.roadmap.title)}</h2>
      <p class="sec-lead">${esc(t.roadmap.lead)} ${esc(t.roadmap.asOf)} ${esc(dateLabel)}.</p>
      <table class="revs">
        <thead><tr><th scope="col">${esc(t.roadmap.head[0])}</th><th scope="col">${esc(t.roadmap.head[1])}</th><th scope="col">${esc(t.roadmap.head[2])}</th></tr></thead>
        <tbody>${t.roadmap.items.map((r, i) => `<tr class="${r.status}"><td class="rev">${String.fromCharCode(65 + i)}</td><th scope="row"><span class="aim-title">${esc(r.title)}</span><span class="aim-text">${esc(r.text)}</span></th><td><span class="state ${r.status}">${esc(t.roadmap.status[r.status])}</span></td></tr>`).join('')}</tbody>
      </table>
    </div>
  </section>

  <section id="support" class="sec" aria-labelledby="h-support">
    <div class="wrap">
      <h2 id="h-support">${esc(t.support.title)}</h2>
      <p class="sec-lead">${esc(t.support.lead)}</p>
      <ol class="needs">
        ${t.support.needs.map(([k, v]) => `<li><h3>${esc(k)}</h3><p>${esc(v)}</p></li>`).join('\n        ')}
      </ol>
      <div class="reco">
        <p class="plate-title">${esc(t.support.recoTitle)}</p>
        <p>${esc(t.support.reco)}</p>
        <p class="actions"><a class="btn btn-ink" href="mailto:${SITE.email}?subject=${encodeURIComponent(t.support.subject)}">${esc(t.support.button)}</a></p>
        <p class="small">${esc(t.support.note)}</p>
      </div>
    </div>
  </section>

  <section id="connect" class="sec" aria-labelledby="h-connect">
    <div class="wrap connect">
      <h2 id="h-connect">${esc(t.connect.title)}</h2>
      <p class="sec-lead">${esc(t.connect.text)}</p>
      <p class="mail"><a href="mailto:${SITE.email}">${esc(t.connect.button)}</a></p>
      <ul class="who">${t.connect.who.map((w) => `<li><strong>${esc(w.title)}.</strong> ${esc(w.text)}</li>`).join('')}</ul>
    </div>
  </section>

  <section id="faq" class="sec" aria-labelledby="h-faq">
    <div class="wrap faq-wrap">
      <h2 id="h-faq">${esc(t.faq.title)}</h2>
      <div class="faq">
        ${t.faq.items.map((f) => `<details><summary>${esc(f.q)}</summary><p>${esc(f.a)}</p></details>`).join('\n        ')}
      </div>
    </div>
  </section>
</main>

<footer class="site-footer">
  <div class="wrap titleblock">
    <div class="tb-cell tb-name"><a class="brand" href="${t.path}">${logoSvg()}</a><p>${esc(t.footer.about)}</p></div>
    <nav class="tb-cell" aria-label="${esc(t.footer.site)}"><p class="plate-title">${esc(t.footer.site)}</p><ul class="tb-list">${t.nav.map((n) => `<li><a href="#${n.id}">${esc(n.label)}</a></li>`).join('')}</ul></nav>
    <div class="tb-cell"><p class="plate-title">${esc(t.footer.contact)}</p><ul class="tb-list"><li><a href="mailto:${SITE.email}">${SITE.email}</a></li><li><a href="${t.altPath}" hreflang="${t.altLang}" lang="${t.altLang}">${esc(t.altLabel)}</a></li></ul></div>
    <div class="tb-cell"><p class="plate-title">${esc(t.footer.sources)}</p><dl class="tb-credits">${t.footer.credits.map(([k, v, url]) => `<div><dt>${esc(k)}</dt><dd>${url ? `<a href="${esc(url)}" rel="noopener">${esc(v)}</a>` : esc(v)}</dd></div>`).join('')}</dl></div>
    <div class="tb-cell tb-wide"><p class="small">${esc(t.footer.disclaimer)}</p><p class="small tb-copy">© ${ctx.date.getFullYear()} ${SITE.name}. ${esc(t.footer.rights)}</p></div>
  </div>
</footer>
</body>
</html>
`;
}

export function render404(ctx) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>404 · TrochaHN</title>
<meta name="robots" content="noindex">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/${ctx.assets.css}">
<script src="/assets/${ctx.assets.theme}"></script>
</head>
<body>
<header class="site-header"><div class="wrap bar"><a class="brand" href="/">${logoSvg()}</a></div></header>
<main class="sec"><div class="wrap">
  <h1>This road does not lead anywhere. · Este camino no lleva a ningún lado.</h1>
  <p class="actions"><a class="btn btn-ink" href="/">Home</a> <a class="btn btn-line" href="/es/">Inicio (español)</a></p>
</div></main>
</body>
</html>
`;
}
