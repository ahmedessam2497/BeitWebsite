/* ============================================================
   Website leads: SAVED FIRST, then sent to the Google Sheet.
   Shared by the NōMA and Beit sites (same file in both repos, same storage).

   POST /api/lead                  save one lead (JSON), then forward it to the Apps Script
                                   (sheet row + team email). If the sheet can't be reached,
                                   the lead stays saved as "pending" and is re-sent later.
   GET  /api/lead?action=sync      re-send every pending lead (safe to call any time, no key).
                                   Called by the daily Vercel cron, the GitHub Action every
                                   15 minutes, and after every new lead.
   GET  /api/lead?action=list&key=LEADS_ADMIN_KEY            backup list of every lead (page)
   GET  /api/lead?action=list&key=LEADS_ADMIN_KEY&format=csv  same, as a CSV download
   GET  /api/lead?action=delete&id=…&key=…                   remove a TEST lead (test:true only)

   Every lead has an ID, and the Apps Script skips an ID already in the sheet,
   so a retry never creates a second row or a second email.

   Vercel environment variables:
     KV_REST_API_URL + KV_REST_API_TOKEN   (added by Vercel Storage → Upstash for Redis;
                                            UPSTASH_REDIS_REST_URL / _TOKEN also accepted)
     LEADS_ADMIN_KEY                       password for the backup list
     LEADS_SCRIPT_URL                      optional; Apps Script web app (default below)
   ============================================================ */
var SCRIPT_URL = process.env.LEADS_SCRIPT_URL ||
  'https://script.google.com/macros/s/AKfycbzESMhQ1vNglbmAJ-1n6ceP4XBpuvlqz-XAkINKVxLD7nWz4gu6zBiscXG0MgGvPn4_/exec';
var R_URL = (process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL || '').replace(/\/$/, '');
var R_TOKEN = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN || '';
var ADMIN_KEY = process.env.LEADS_ADMIN_KEY || '';

async function redis(cmds) {
  if (!R_URL || !R_TOKEN) throw new Error('lead storage is not connected (KV_REST_API_URL / KV_REST_API_TOKEN missing)');
  var r = await fetch(R_URL + '/pipeline', {
    method: 'POST', headers: { Authorization: 'Bearer ' + R_TOKEN, 'Content-Type': 'application/json' }, body: JSON.stringify(cmds)
  });
  if (!r.ok) throw new Error('storage HTTP ' + r.status);
  var out = await r.json();
  return out.map(function (x) { if (x && x.error) throw new Error(x.error); return x && x.result; });
}

function newId() { return Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10); }

function clean(body) {
  var d = {}, n = 0;
  for (var k in body) {
    if (n >= 40 || !/^[a-zA-Z_]{1,30}$/.test(k)) continue;
    var v = body[k];
    if (typeof v === 'boolean') d[k] = v;
    else if (typeof v === 'number' || typeof v === 'string') d[k] = String(v).slice(0, 3000);
    else continue;
    n++;
  }
  return d;
}

/* Sends one saved lead to the Apps Script. Resolves true only when the sheet confirms it. */
async function forward(rec) {
  var ctl = new AbortController(), t = setTimeout(function () { ctl.abort(); }, 9000);
  try {
    var r = await fetch(SCRIPT_URL, {
      method: 'POST', redirect: 'follow', signal: ctl.signal,
      headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body: JSON.stringify(Object.assign({}, rec.data, { id: rec.id, via: 'server', receivedAt: rec.receivedAt }))
    });
    var txt = await r.text(), j = {};
    try { j = JSON.parse(txt); } catch (e) { throw new Error('sheet replied HTTP ' + r.status + ': ' + txt.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').slice(0, 150)); }
    if (j.ok !== true) throw new Error('sheet did not save it' + (j.error ? ': ' + j.error : ''));
    return true;
  } finally { clearTimeout(t); }
}

async function attempt(rec) {
  var ok = false;
  try { ok = await forward(rec); rec.lastError = ''; }
  catch (e) { rec.lastError = String(e && e.message || e).slice(0, 300); }
  rec.attempts = (rec.attempts || 0) + 1;
  rec.lastAttempt = new Date().toISOString();
  if (ok) { rec.synced = true; rec.syncedAt = rec.lastAttempt; }
  try {
    await redis(ok ? [['SET', 'lead:' + rec.id, JSON.stringify(rec)], ['SREM', 'leads:pending', rec.id]]
                   : [['SET', 'lead:' + rec.id, JSON.stringify(rec)]]);
  } catch (e) {}
  return ok;
}

async function syncPending(limit, until) {
  var ids = (await redis([['SMEMBERS', 'leads:pending']]))[0] || [];
  var tried = 0, done = 0;
  for (var i = 0; i < ids.length && tried < limit && Date.now() < until; i++) {
    var raw = (await redis([['GET', 'lead:' + ids[i]]]))[0];
    if (!raw) { await redis([['SREM', 'leads:pending', ids[i]]]); continue; }
    var rec = JSON.parse(raw);
    if (rec.synced) { await redis([['SREM', 'leads:pending', ids[i]]]); continue; }
    tried++;
    if (await attempt(rec)) done++;
  }
  return { pending: ids.length - done, tried: tried, synced: done };
}

function label(d) {
  if (d.site === 'beit') return d.type === 'event' ? 'Beit · Event' : d.type === 'partner' ? 'Beit · Partner' : 'Beit · Booking request';
  if (d.type === 'enquiry') return 'NoMA · ' + (d.kind || 'Enquiry');
  return d.property === 'partner' ? 'NoMA · Partner' : 'NoMA · Waitlist' + (d.property ? ' (' + d.property + ')' : '');
}
function details(d) {
  var skip = { site: 1, type: 1, name: 1, email: 1, phone: 1, source: 1, test: 1, id: 1, via: 1 };
  if (d.property === 'partner') skip.property = 1;
  return Object.keys(d).filter(function (k) { return !skip[k] && d[k] !== '' && d[k] != null; })
    .map(function (k) { return k + ': ' + d[k]; }).join(' | ');
}
function cairo(iso) { try { return new Date(iso).toLocaleString('en-GB', { timeZone: 'Africa/Cairo' }); } catch (e) { return iso; } }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function csvCell(s) { s = String(s == null ? '' : s); if (/^[=+\-@]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; }

async function list(req, res, q) {
  if (!ADMIN_KEY || q.key !== ADMIN_KEY) { res.statusCode = 401; return res.end('Not allowed'); }
  var ids = (await redis([['ZREVRANGE', 'leads', 0, 4999]]))[0] || [];
  var recs = [];
  for (var i = 0; i < ids.length; i += 200) {
    var chunk = ids.slice(i, i + 200);
    var vals = (await redis([['MGET'].concat(chunk.map(function (id) { return 'lead:' + id; }))]))[0] || [];
    vals.forEach(function (v) { if (v) recs.push(JSON.parse(v)); });
  }
  var rows = recs.map(function (r) {
    var d = r.data || {};
    return [cairo(r.receivedAt), label(d), d.name, d.email, d.phone, details(d), d.source,
      r.synced ? 'Yes' : 'NOT YET', r.attempts || 0, r.lastError || '', d.test ? 'TEST' : '', r.id];
  });
  var head = ['Received (Cairo)', 'Form', 'Name', 'Email', 'Phone', 'Details', 'Page', 'In sheet', 'Attempts', 'Last error', 'Test', 'Lead ID'];
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('X-Robots-Tag', 'noindex');
  if (q.format === 'csv') {
    res.setHeader('Content-Type', 'text/csv; charset=utf-8');
    res.setHeader('Content-Disposition', 'attachment; filename="website-leads-backup.csv"');
    return res.end('\ufeff' + [head].concat(rows).map(function (r) { return r.map(csvCell).join(','); }).join('\r\n'));
  }
  var pend = recs.filter(function (r) { return !r.synced; }).length;
  var k = encodeURIComponent(q.key);
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  res.end('<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Website leads backup</title>' +
    '<style>body{font:14px Arial,sans-serif;margin:24px;color:#222}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top}th{background:#f4f4f4;position:sticky;top:0}.no{color:#b00020;font-weight:bold}a.b{display:inline-block;background:#393B43;color:#fff;padding:8px 14px;border-radius:6px;text-decoration:none;margin-right:8px}</style>' +
    '<h2>Website leads backup (NoMA + Beit)</h2><p>' + recs.length + ' leads saved · ' +
    (pend ? '<span class="no">' + pend + ' not in the sheet yet</span>' : 'all in the sheet') + '</p>' +
    '<p><a class="b" href="?action=list&format=csv&key=' + k + '">Download CSV</a>' +
    '<a class="b" href="?action=sync">Re-send unsent leads now</a></p><table><tr>' +
    head.map(function (h) { return '<th>' + esc(h) + '</th>'; }).join('') + '</tr>' +
    rows.map(function (r) { return '<tr>' + r.map(function (c, i) { return '<td' + (i === 7 && c !== 'Yes' ? ' class="no"' : '') + '>' + esc(c) + '</td>'; }).join('') + '</tr>'; }).join('') +
    '</table>');
}

module.exports = async function handler(req, res) {
  var q = req.query || {};
  res.setHeader('Content-Type', 'application/json');
  try {
    if (req.method === 'GET' && q.action === 'list') return await list(req, res, q);
    if (req.method === 'GET' && q.action === 'sync') {
      var s = await syncPending(25, Date.now() + 8000);
      return res.end(JSON.stringify(Object.assign({ ok: true }, s)));
    }
    if (req.method === 'GET' && q.action === 'delete') {
      if (!ADMIN_KEY || q.key !== ADMIN_KEY) { res.statusCode = 401; return res.end('{"ok":false}'); }
      var raw = (await redis([['GET', 'lead:' + q.id]]))[0];
      if (!raw || !(JSON.parse(raw).data || {}).test) { res.statusCode = 400; return res.end('{"ok":false,"error":"only test leads can be deleted"}'); }
      await redis([['DEL', 'lead:' + q.id], ['ZREM', 'leads', q.id], ['SREM', 'leads:pending', q.id]]);
      return res.end('{"ok":true}');
    }
    if (req.method !== 'POST') { res.statusCode = 405; return res.end('{"ok":false}'); }

    var body = req.body;
    if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = {}; } }
    var d = clean(body || {});
    if (d.website) return res.end('{"ok":true}');                    // spam trap
    if (!d.email && !d.phone) { res.statusCode = 400; return res.end('{"ok":false,"error":"email or phone needed"}'); }
    var id = /^[A-Za-z0-9_-]{8,64}$/.test(d.id || '') ? d.id : newId();
    delete d.id; delete d.via;
    var rec = { id: id, receivedAt: new Date().toISOString(), data: d, synced: false, attempts: 0, lastError: '' };

    var saved = false, synced = false;
    try {
      var put = await redis([['SET', 'lead:' + id, JSON.stringify(rec), 'NX']]);
      if (put[0] === 'OK') {
        await redis([['ZADD', 'leads', Date.now(), id], ['SADD', 'leads:pending', id]]);
      } else {                                                       // same lead sent again (browser retry)
        var old = JSON.parse((await redis([['GET', 'lead:' + id]]))[0] || 'null');
        if (old) rec = old;
      }
      saved = true;
    } catch (e) { console.error('lead store failed', e); }

    if (rec.synced) synced = true;
    else if (saved) synced = await attempt(rec);
    else { try { synced = await forward(rec); } catch (e) { console.error('lead forward failed', e); } }

    if (!saved && !synced) { res.statusCode = 502; return res.end('{"ok":false}'); }
    if (saved && synced) { try { await syncPending(3, Date.now() + 3000); } catch (e) {} }   // catch up on older ones
    return res.end(JSON.stringify({ ok: true, id: id, saved: saved, synced: synced }));
  } catch (e) {
    console.error(e);
    res.statusCode = 500;
    return res.end('{"ok":false}');
  }
};
