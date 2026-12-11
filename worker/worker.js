/**
 * عدّاد نقرات دليل تطوان — Cloudflare Worker + D1 (الخطة المجانية).
 * لا يحفظ عنوان IP ولا كوكيز ولا معرّف زائر. يحفظ فقط: النشاط، نوع النقرة، واليوم.
 *
 *   POST /hit    {"b":"slug","t":"call|wa|map"}
 *   GET  /stats?token=...&b=slug     -> {"b":"slug","total":n,"days":[{"d":"2026-12-11","call":n,...}]}
 *   GET  /stats?token=...            -> كل الأنشطة مجمّعة (للأدمن فقط)
 */
const ORIGINS = ['https://taddali.github.io'];

function cors(origin) {
  const ok = ORIGINS.includes(origin) ? origin : ORIGINS[0];
  return {
    'Access-Control-Allow-Origin': ok,
    'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
    'Access-Control-Allow-Headers': 'content-type',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin'
  };
}

function moroccoDay() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Casablanca' }).format(new Date());
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get('Origin') || '';
    const h = cors(origin);

    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: h });

    if (url.pathname === '/hit' && request.method === 'POST') {
      let body;
      try { body = await request.json(); } catch (e) { return new Response('bad json', { status: 400, headers: h }); }
      const b = String(body.b || ''), t = String(body.t || '');
      if (!/^[a-z0-9-]{1,80}$/.test(b) || !['call', 'wa', 'map'].includes(t)) {
        return new Response('bad params', { status: 400, headers: h });
      }
      await env.DB.prepare('INSERT INTO hits (b, t, day) VALUES (?, ?, ?)').bind(b, t, moroccoDay()).run();
      return new Response(null, { status: 204, headers: h });
    }

    if (url.pathname === '/stats' && request.method === 'GET') {
      const token = url.searchParams.get('token') || '';
      if (!env.STATS_TOKEN || token !== env.STATS_TOKEN) {
        return new Response('forbidden', { status: 403, headers: h });
      }
      const b = url.searchParams.get('b');
      const rows = b
        ? await env.DB.prepare('SELECT day AS d, t, COUNT(*) AS n FROM hits WHERE b = ? GROUP BY day, t ORDER BY day DESC LIMIT 400').bind(b).all()
        : await env.DB.prepare('SELECT b, t, COUNT(*) AS n FROM hits GROUP BY b, t').all();
      return new Response(JSON.stringify({ rows: rows.results }), {
        headers: { ...h, 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }
      });
    }

    return new Response('dalil-tetouan-counter', { status: 200, headers: h });
  }
};
