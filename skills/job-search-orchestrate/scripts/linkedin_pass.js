async (page) => {
  // deep linkedin pass: read-only job card collection through the same voyager calls the jobs pages make.
  // usage: run in the logged-in job browser with the playwright mcp tool browser_run_code_unsafe (filename=this file).
  // browser scripts cannot read env vars or files, so the orchestrating session rewrites the marked
  // /*KEYWORDS*/ and /*GEOS*/ lines from the profile before the first call:
  //   KEYWORDS = every title in targets.tracks[].titles
  //   GEOS     = { <label>: <linkedin geoId> } for "Worldwide" plus each of location.eligible_regions that
  //              linkedin knows as a location (read the geoId from a jobs search url after picking the location)
  // run repeatedly; each call works until TIME_BUDGET_MS is used, keeps progress in window.__liPass (so do not
  // navigate between calls), and returns a short status. when status is "done", save the cards with browser_evaluate:
  //   function "() => JSON.stringify({ cards: window.__liPass.cards, log: window.__liPass.log })",
  //   filename "<absolute path inside the browser's allowed output roots>/li_pass.json"
  // SOURCE: 'all' | 'collections' | 'search' ; changing it (or RESET) starts a fresh pass.
  const SOURCE = 'all';
  const RESET = false;
  const TIME_BUDGET_MS = 200000;
  const PAUSE_MS = [2200, 3600];
  const COLLECTION_PAGES = 5;
  const SEARCH_PAGES = 5;
  const COLLECTIONS = ['recommended', 'top-applicant', 'easy-apply', 'remote-jobs'];
  const KEYWORDS = /*KEYWORDS*/['Software Engineer']/*END*/;
  // 92000000 is linkedin's worldwide geoId; add one entry per eligible region
  const GEOS = /*GEOS*/{ Worldwide: 92000000 }/*END*/;
  // fallbacks; the live ids are picked up from the page's own requests when present
  const FALLBACK_COLLECTION_QUERY_ID = 'voyagerJobsDashJobCards.fc1f897bcf2dc9afd5184ef3e9ed589b';
  const FALLBACK_SEARCH_DECORATION = 'com.linkedin.voyager.dash.deco.jobs.search.JobSearchCardsCollection-221';

  if (!/linkedin\.com\/(jobs|feed)/.test(await page.url())) {
    await page.goto('https://www.linkedin.com/jobs/collections/recommended/');
    await page.waitForTimeout(4000);
  }
  if (/\/(login|checkpoint|authwall|uas\/)/.test(await page.url())) return { status: 'stopped', reason: 'login wall: ' + (await page.url()) };

  return await page.evaluate(async (cfg) => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const jitter = () => cfg.PAUSE_MS[0] + Math.random() * (cfg.PAUSE_MS[1] - cfg.PAUSE_MS[0]);
    const started = Date.now();
    const csrf = (document.cookie.match(/JSESSIONID="?([^";]+)/) || [])[1];
    if (!csrf) return { status: 'stopped', reason: 'no JSESSIONID cookie (logged out?)' };

    const entries = performance.getEntriesByType('resource').map((e) => e.name);
    const qid = (entries.filter((u) => u.includes('jobCollectionSlug')).map((u) => (u.match(/queryId=(voyagerJobsDashJobCards\.[0-9a-f]+)/) || [])[1]).filter(Boolean)[0]) || cfg.FALLBACK_COLLECTION_QUERY_ID;
    const deco = (entries.map((u) => (u.match(/voyagerJobsDashJobCards\?decorationId=([^&]+)/) || [])[1]).filter(Boolean)[0]) || cfg.FALLBACK_SEARCH_DECORATION;

    let st = window.__liPass;
    if (!st || cfg.RESET || st.source !== cfg.SOURCE) {
      const units = [];
      if (cfg.SOURCE !== 'search') for (const slug of cfg.COLLECTIONS) units.push({ kind: 'collection', slug, page: 0 });
      if (cfg.SOURCE !== 'collections') for (const [geo, geoId] of Object.entries(cfg.GEOS)) for (const kw of cfg.KEYWORDS) units.push({ kind: 'search', kw, geo, geoId, page: 0 });
      st = window.__liPass = { source: cfg.SOURCE, units, cards: {}, log: [], calls: 0, startedAt: new Date().toISOString() };
    }

    const hdrs = { 'csrf-token': csrf, accept: 'application/vnd.linkedin.normalized+json+2.1', 'x-restli-protocol-version': '2.0.0' };
    const parseCards = (j, label) => {
      const out = [];
      for (const c of j.included || []) {
        if (!(c.$type || '').endsWith('JobPostingCard') || !c.primaryDescription) continue;
        const id = (c.entityUrn.match(/\((\d+),/) || [])[1];
        if (!id) continue;
        const loc = (c.secondaryDescription && c.secondaryDescription.text) || '';
        const wt = (loc.match(/\((Remote|Hybrid|On-site)\)\s*$/) || [])[1] || '';
        const foot = c.footerItems || [];
        const listed = (foot.find((f) => f.type === 'LISTED_DATE') || {}).timeAt;
        const texts = foot.map((f) => (f.text && f.text.text) || '').concat([(c.tertiaryDescription && c.tertiaryDescription.text) || '']);
        out.push({ id, title: (c.jobPostingTitle || (c.title && c.title.text) || '').trim(), company: (c.primaryDescription.text || '').trim(),
          location: loc.replace(/\s*\((Remote|Hybrid|On-site)\)\s*$/, '').trim(), workplace: wt,
          listed: listed ? new Date(listed).toISOString().slice(0, 10) : '', applicants: texts.find((t) => /applicant/i.test(t)) || '',
          easy_apply: foot.some((f) => f.type === 'EASY_APPLY_TEXT'), promoted: foot.some((f) => f.type === 'PROMOTED'), source: label });
      }
      return out;
    };

    while (st.units.length) {
      if (Date.now() - started > cfg.TIME_BUDGET_MS) break;
      const u = st.units[0];
      let url, label, pages;
      if (u.kind === 'collection') {
        url = `/voyager/api/graphql?variables=(count:24,jobCollectionSlug:${u.slug},query:(origin:GENERIC_JOB_COLLECTIONS_LANDING),start:${u.page * 24})&queryId=${qid}`;
        label = 'collection:' + u.slug; pages = cfg.COLLECTION_PAGES;
      } else {
        const kw = encodeURIComponent(u.kw);
        url = `/voyager/api/voyagerJobsDashJobCards?decorationId=${deco}&count=25&q=jobSearch&query=(origin:JOB_SEARCH_PAGE_JOB_FILTER,keywords:${kw},locationUnion:(geoId:${u.geoId}),selectedFilters:(timePostedRange:List(r604800),workplaceType:List(2)),spellCorrectionEnabled:true)&start=${u.page * 25}`;
        label = `search:${u.kw}@${u.geo}`; pages = cfg.SEARCH_PAGES;
      }
      let r;
      try { r = await fetch(url, { headers: hdrs, credentials: 'include' }); } catch (e) { return { status: 'stopped', reason: 'fetch error ' + e.message, at: label }; }
      st.calls++;
      if (r.redirected && /(login|checkpoint|authwall)/.test(r.url)) return { status: 'stopped', reason: 'login/checkpoint redirect', at: label };
      if ([401, 403, 429, 999].includes(r.status)) return { status: 'stopped', reason: 'http ' + r.status + ' (rate limit or unusual activity)', at: label, calls: st.calls };
      let j = null;
      if (r.ok) { try { j = await r.json(); } catch (e) { j = null; } }
      if (!j) { st.log.push(`${label} p${u.page}: http ${r.status}, no json`); st.units.shift(); await sleep(jitter()); continue; }
      const cards = parseCards(j, label);
      let fresh = 0;
      for (const c of cards) {
        const prev = st.cards[c.id];
        if (prev) { if (!prev.sources.includes(label)) prev.sources.push(label); continue; }
        fresh++;
        const { source, ...rest } = c;
        st.cards[c.id] = { ...rest, sources: [label] };
      }
      st.log.push(`${label} p${u.page}: ${cards.length} cards, ${fresh} new`);
      u.page++;
      // a page with nothing new (or a short page) means the rest of this query is exhausted or repeats
      if (!cards.length || (u.kind === 'search' && !fresh) || cards.length < 20 || u.page >= pages) st.units.shift();
      await sleep(jitter());
    }
    return { status: st.units.length ? 'continue' : 'done', remaining_units: st.units.length, cards: Object.keys(st.cards).length,
      calls: st.calls, last: st.log.slice(-3) };
  }, { SOURCE, RESET, TIME_BUDGET_MS, PAUSE_MS, COLLECTION_PAGES, SEARCH_PAGES, COLLECTIONS, KEYWORDS, GEOS,
    FALLBACK_COLLECTION_QUERY_ID, FALLBACK_SEARCH_DECORATION });
}
