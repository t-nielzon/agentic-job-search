async (page) => {
  // read-only pass over job-alert emails in the gmail account that is logged in to the job browser.
  // it lists matching threads, then reads each message through gmail's "show original" view (view=om),
  // which does not open the thread and so leaves unread alerts unread. job ids are pulled from linkedin
  // job links in the alert bodies, so it suits linkedin alerts and any sender that links linkedin postings.
  // usage: run with browser_run_code_unsafe (filename=this file). browser scripts cannot read env vars or
  // files, so the orchestrating session rewrites the marked lines first:
  //   /*QUERIES*/          gmail search queries, one per alert sender, e.g. 'from:<alert sender> newer_than:7d'
  //   /*EXPECTED_ACCOUNT*/ the address the alerts go to (the profile's identity email, or whichever inbox
  //                        receives the alerts); empty skips the check
  //   /*MAILBOX_INDEX*/    the /mail/u/<n>/ index of that account when several are signed in
  // returns counts only; the full { <jobId>: { subjects, from } } map is left in window.__liGmail, saved with:
  //   browser_evaluate function "() => JSON.stringify(window.__liGmail)",
  //   filename "<absolute path inside the browser's allowed output roots>/li_gmail.json"
  const QUERIES = /*QUERIES*/['from:jobalerts-noreply@linkedin.com newer_than:7d', 'from:jobs-noreply@linkedin.com newer_than:7d']/*END*/;
  const EXPECTED_ACCOUNT = /*EXPECTED_ACCOUNT*/''/*END*/;
  const MAILBOX_INDEX = /*MAILBOX_INDEX*/0/*END*/;
  const MAX_THREADS_PER_QUERY = 100;
  const PAUSE_MS = 1500;

  const out = { status: 'done', account: '', threads: 0, messages: 0, ids: {}, per_query: {} };
  for (const q of QUERIES) {
    await page.goto(`https://mail.google.com/mail/u/${MAILBOX_INDEX}/#search/` + encodeURIComponent(q).replace(/%20/g, '+'));
    await page.waitForTimeout(5000);
    if (/accounts\.google\.com|ServiceLogin/.test(page.url())) return { status: 'stopped', reason: 'gmail login wall' };
    out.account = (await page.title()).replace(/^.* - (\S+@\S+) - Gmail$/, '$1');
    // a wrong signed-in account would read someone else's mail, so stop rather than guess
    if (EXPECTED_ACCOUNT && out.account !== EXPECTED_ACCOUNT) return { status: 'stopped', reason: 'unexpected gmail account: ' + out.account };
    const res = await page.evaluate(async (cfg) => {
      const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
      const ik = (window.GLOBALS || [])[9];
      if (!ik) return { error: 'no ik' };
      const seen = new Set();
      // gmail pages 50 rows; the "older" button only pages the visible list, so scroll pages are read in turn
      for (let p = 0; p < 4; p++) {
        [...document.querySelectorAll('tr.zA')].filter((r) => r.offsetParent).forEach((r) => {
          const t = r.querySelector('[data-thread-id]');
          if (t) seen.add(t.getAttribute('data-thread-id').replace('#thread-f:', ''));
        });
        const older = document.querySelector('div[aria-label="Older"]:not([aria-disabled="true"])');
        if (!older || seen.size >= cfg.MAX) break;
        older.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
        older.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
        await sleep(3000);
      }
      const ids = {};
      let messages = 0;
      for (const tid of [...seen].slice(0, cfg.MAX)) {
        const r = await fetch(`/mail/u/${cfg.MAILBOX_INDEX}/?ik=${ik}&view=om&permmsgid=msg-f:${tid}`, { credentials: 'include' });
        if (!r.ok) continue;
        messages++;
        const html = await r.text();
        // gmail enforces trusted types, so the <pre> body is cut out with a regex instead of DOMParser
        const pre = ((html.match(/<pre[^>]*>([\s\S]*?)<\/pre>/) || [])[1] || html)
          .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&');
        // undo quoted-printable soft breaks and =3D so the links are whole again
        const raw = pre.replace(/=\r?\n/g, '').replace(/=3D/gi, '=');
        const subject = ((raw.match(/^Subject: (.*)$/m) || [])[1] || '').slice(0, 140);
        for (const m of raw.matchAll(/linkedin\.com\/(?:comm\/)?jobs\/view\/(\d{8,})/g)) {
          const id = m[1];
          ids[id] = ids[id] || { subjects: [] };
          if (subject && !ids[id].subjects.includes(subject)) ids[id].subjects.push(subject);
        }
        await sleep(cfg.PAUSE_MS);
      }
      return { threads: seen.size, messages, ids };
    }, { MAX: MAX_THREADS_PER_QUERY, PAUSE_MS, MAILBOX_INDEX });
    if (res.error) return { status: 'stopped', reason: res.error };
    out.threads += res.threads; out.messages += res.messages;
    out.per_query[q] = { threads: res.threads, job_ids: Object.keys(res.ids).length };
    for (const [id, v] of Object.entries(res.ids)) {
      const cur = out.ids[id] || (out.ids[id] = { subjects: [], from: q.split(' ')[0] });
      v.subjects.forEach((s) => { if (!cur.subjects.includes(s)) cur.subjects.push(s); });
    }
  }
  await page.evaluate((o) => { window.__liGmail = o; }, out);
  return { status: out.status, account: out.account, threads: out.threads, messages: out.messages,
    job_ids: Object.keys(out.ids).length, per_query: out.per_query };
}
