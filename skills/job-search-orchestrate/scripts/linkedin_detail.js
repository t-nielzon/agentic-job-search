async (page) => {
  // read-only voyager posting details for a list of job ids, about one call per 2 s.
  // usage: run in the logged-in job browser with browser_run_code_unsafe (filename=this file).
  // browser scripts cannot read env vars or files, so the orchestrating session rewrites the marked lines first:
  //   /*IDS*/          the job ids to read (for example the ids collected by linkedin_pass.js)
  //   /*REGION_TERMS*/ words that signal eligibility for the user: country, cities and regions from
  //                    location.country and location.eligible_regions, plus the local currency code
  // run repeatedly until status is "done" (progress lives in window.__liDetail; do not navigate between calls),
  // then save with browser_evaluate: function "() => JSON.stringify(window.__liDetail.out)",
  //   filename "<absolute path inside the browser's allowed output roots>/li_detail.json"
  const IDS = /*IDS*/[]/*END*/;
  const REGION_TERMS = /*REGION_TERMS*/[]/*END*/;
  const TIME_BUDGET_MS = 200000;
  const PAUSE_MS = [1800, 2600];
  const DECORATION = 'com.linkedin.voyager.deco.jobs.web.shared.WebFullJobPosting-65';

  if (!/linkedin\.com\//.test(await page.url())) {
    await page.goto('https://www.linkedin.com/jobs/');
    await page.waitForTimeout(4000);
  }
  if (/\/(login|checkpoint|authwall|uas\/)/.test(await page.url())) return { status: 'stopped', reason: 'login wall: ' + (await page.url()) };

  return await page.evaluate(async (cfg) => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const started = Date.now();
    const csrf = (document.cookie.match(/JSESSIONID="?([^";]+)/) || [])[1];
    if (!csrf) return { status: 'stopped', reason: 'no JSESSIONID cookie (logged out?)' };
    const key = cfg.IDS.join(',');
    let st = window.__liDetail;
    if (!st || st.key !== key) st = window.__liDetail = { key, todo: cfg.IDS.slice(), out: {}, calls: 0 };
    const hdrs = { 'csrf-token': csrf, accept: 'application/vnd.linkedin.normalized+json+2.1', 'x-restli-protocol-version': '2.0.0' };
    // only the sentences that decide eligibility and hours are kept, so the output stays small
    const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const regionAlt = cfg.REGION_TERMS.map(esc).join('|');
    const ELIG = new RegExp('(' + (regionAlt ? regionAlt + '|' : '') + String.raw`\bapac\b|\bemea\b|asia|europe|worldwide|anywhere|global|time ?zone|timezone|\b[A-Z]{2,4}T\b|\bEST\b|\bPST\b|\bET\b|\bPT\b|\bCET\b|\bUTC\b|\bGMT\b|overlap|business hours|must (be|reside|live)|based in|located in|eligib|work authori[sz]|right to work|citizen|resident|visa|contractor|salary|per hour|\/hr|\bUSD\b|\bEUR\b|\$\s?\d|€\s?\d)`, 'i');

    while (st.todo.length) {
      if (Date.now() - started > cfg.TIME_BUDGET_MS) break;
      const id = st.todo[0];
      let r;
      try { r = await fetch(`/voyager/api/jobs/jobPostings/${id}?decorationId=${cfg.DECORATION}`, { headers: hdrs, credentials: 'include' }); }
      catch (e) { return { status: 'stopped', reason: 'fetch error ' + e.message, at: id }; }
      st.calls++;
      if (r.redirected && /(login|checkpoint|authwall)/.test(r.url)) return { status: 'stopped', reason: 'login/checkpoint redirect', at: id };
      if ([401, 403, 429, 999].includes(r.status)) return { status: 'stopped', reason: 'http ' + r.status + ' (rate limit or unusual activity)', at: id, calls: st.calls };
      st.todo.shift();
      if (!r.ok) { st.out[id] = { id, error: 'http ' + r.status }; await sleep(cfg.PAUSE_MS[0]); continue; }
      let j; try { j = await r.json(); } catch (e) { st.out[id] = { id, error: 'bad json' }; continue; }
      const d = j.data || {}; const inc = j.included || [];
      const company = (inc.find((x) => (x.$type || '').endsWith('organization.Company')) || {}).name
        || ((d.companyDetails || {}).companyName) || '';
      const wt = inc.filter((x) => (x.$type || '').endsWith('WorkplaceType')).map((x) => x.localizedName).join('/')
        || (d.workRemoteAllowed ? 'Remote' : '');
      const am = d.applyMethod || {};
      const text = ((d.description && d.description.text) || '').replace(/\s+/g, ' ');
      const sentences = text.split(/(?<=[.!?•])\s+|\s[-–•]\s/).filter((s) => ELIG.test(s)).map((s) => s.trim().slice(0, 220));
      st.out[id] = { id, title: d.title || '', company, location: d.formattedLocation || '', workplace: wt,
        remote_allowed: !!d.workRemoteAllowed, applies: d.applies, views: d.views, state: d.jobState,
        closed: !!d.closedAt, listed: d.listedAt ? new Date(d.listedAt).toISOString().slice(0, 10) : '',
        apply_url: am.companyApplyUrl || '', easy_apply: /OnsiteApply/.test(am.$type || ''),
        employment: d.formattedEmploymentStatus || '', level: d.formattedExperienceLevel || '',
        excerpt: [...new Set(sentences)].slice(0, 8).join(' | ').slice(0, 1200) };
      await sleep(cfg.PAUSE_MS[0] + Math.random() * (cfg.PAUSE_MS[1] - cfg.PAUSE_MS[0]));
    }
    return { status: st.todo.length ? 'continue' : 'done', remaining: st.todo.length, fetched: Object.keys(st.out).length, calls: st.calls };
  }, { IDS, REGION_TERMS, TIME_BUDGET_MS, PAUSE_MS, DECORATION });
}
