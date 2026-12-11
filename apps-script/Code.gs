/**
 * عدّاد نقرات دليل تطوان — Google Apps Script مربوط بجدول Google.
 * كل نقرة تُضاف سطرا واحدا: الوقت، معرّف النشاط، نوع النقرة، اليوم.
 * لا IP، لا كوكيز، لا معرّف زائر.
 */
const WRITE_KEY = 'dalil-tetouan-2026';
const STATS_TOKEN = 'PASTE_STATS_TOKEN';
const SHEET_TAB = 'hits';
const ALLOWED = ['call', 'wa', 'map'];

function sheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(SHEET_TAB);
  if (!sh) {
    sh = ss.insertSheet(SHEET_TAB);
    sh.appendRow(['ts', 'biz', 'type', 'day']);
    sh.setFrozenRows(1);
  }
  return sh;
}

function out_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  try {
    const raw = (e && e.postData && e.postData.contents) || '{}';
    const body = JSON.parse(raw);
    const b = String(body.b || '');
    const t = String(body.t || '');
    const k = String(body.k || '');
    if (k !== WRITE_KEY) return out_({ ok: false, why: 'key' });
    if (!/^[a-z0-9-]{1,80}$/.test(b)) return out_({ ok: false, why: 'biz' });
    if (ALLOWED.indexOf(t) === -1) return out_({ ok: false, why: 'type' });
    const day = Utilities.formatDate(new Date(), 'Africa/Casablanca', 'yyyy-MM-dd');
    const lock = LockService.getScriptLock();
    lock.waitLock(8000);
    try {
      sheet_().appendRow([new Date(), b, t, day]);
    } finally {
      lock.releaseLock();
    }
    return out_({ ok: true });
  } catch (err) {
    return out_({ ok: false, why: String(err) });
  }
}

function doGet(e) {
  const p = (e && e.parameter) || {};
  if (!STATS_TOKEN || STATS_TOKEN === 'PASTE_STATS_TOKEN' || p.token !== STATS_TOKEN) {
    return out_({ error: 'forbidden' });
  }
  const rows = sheet_().getDataRange().getValues();
  const acc = {};
  for (let i = 1; i < rows.length; i++) {
    const b = String(rows[i][1] || ''), t = String(rows[i][2] || '');
    if (!b || ALLOWED.indexOf(t) === -1) continue;
    const key = b + '|' + t;
    acc[key] = (acc[key] || 0) + 1;
  }
  const list = Object.keys(acc).map(function (k) {
    const parts = k.split('|');
    return { b: parts[0], t: parts[1], n: acc[k] };
  });
  return out_({ rows: list, total: rows.length - 1 });
}

function setup() {
  const sh = sheet_();
  if (sh.getLastRow() === 0) sh.appendRow(['ts', 'biz', 'type', 'day']);
  Logger.log('انشر التطبيق كتطبيق ويب: Execute as Me، ومن لديه الوصول: Anyone.');
}
