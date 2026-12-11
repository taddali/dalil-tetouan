/* دليل تطوان — سكربت الصفحات الثابتة: البحث، حالة الحراسة، نموذج التواصل. */
(function () {
  'use strict';

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function digits(p) { return String(p || '').replace(/[^\d+]/g, ''); }
  function telHref(p) { return 'tel:' + digits(p); }
  function waHref(p, text) {
    var d = digits(p).replace(/^\+/, '');
    if (d.indexOf('0') === 0 && d.length === 10) d = '212' + d.slice(1);
    return 'https://wa.me/' + d + (text ? '?text=' + encodeURIComponent(text) : '');
  }
  function base() {
    var s = document.currentScript && document.currentScript.src || '';
    var i = s.indexOf('/assets/app.js');
    return i >= 0 ? s.slice(0, i) : '';
  }

  /* ------------------------------ البحث ------------------------------ */
  function initSearch() {
    var results = document.getElementById('results');
    if (!results) return;
    var src = results.getAttribute('data-src');
    var qEl = document.getElementById('f-q'), catEl = document.getElementById('f-cat'),
        areaEl = document.getElementById('f-area'), sortEl = document.getElementById('f-sort'),
        countEl = document.getElementById('count'), emptyEl = document.getElementById('empty'),
        form = document.getElementById('filters');
    var data = null;
    var BP = base();

    function card(b) {
      var chips = '<a class="chip chip-cat" href="' + BP + '/c/' + esc(b.c) + '/">' + esc(b.cn) + '</a>';
      if (b.a) chips += '<span class="chip chip-area">' + esc(b.a) + '</span>';
      if (b.sp) chips += '<span class="chip chip-spons">مُموَّل</span>';
      var acts = '';
      if (b.t) {
        acts = '<a class="btn btn-ghost btn-sm" href="' + esc(telHref(b.t)) + '" aria-label="اتصال">☎</a>' +
               '<a class="btn btn-wa btn-sm" href="' + esc(waHref(b.t, 'السلام عليكم، وصلت إلى ' + b.n + ' عبر دليل تطوان')) +
               '" target="_blank" rel="noopener" aria-label="واتساب">واتساب</a>';
      }
      return '<article class="biz"><div class="chips">' + chips + '</div>' +
        '<h3><a href="' + BP + '/p/' + esc(b.id) + '/">' + esc(b.n) + '</a></h3>' +
        (b.d ? '<p class="desc">' + esc(b.d) + '</p>' : '') +
        '<div class="biz-foot"><span class="addr">' + esc(b.ad || 'تطوان') + '</span>' +
        '<span class="actions">' + acts + '</span></div></article>';
    }

    function norm(s) {
      return String(s || '').toLowerCase().replace(/[\u064B-\u0652\u0640]/g, '')
        .replace(/[\u0623\u0625\u0622]/g, '\u0627').replace(/\u0629/g, '\u0647').replace(/\u0649/g, '\u064A');
    }

    function render() {
      if (!data) return;
      var q = norm(qEl.value.trim()), cat = catEl.value, area = areaEl.value, sort = sortEl.value;
      var list = data.items.filter(function (b) {
        if (cat && b.c !== cat) return false;
        if (area && b.a !== area) return false;
        if (q) {
          var hay = norm([b.n, b.d, b.s, b.cn, b.a, b.ad].join(' '));
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
      list.sort(function (x, y) {
        if (x.sp !== y.sp) return x.sp ? -1 : 1;
        if (sort === 'recent') return String(y.v).localeCompare(String(x.v)) || x.n.localeCompare(y.n, 'ar');
        if (sort === 'area') return String(x.a || '').localeCompare(String(y.a || ''), 'ar') || x.n.localeCompare(y.n, 'ar');
        return x.n.localeCompare(y.n, 'ar');
      });
      results.innerHTML = list.map(card).join('');
      countEl.textContent = list.length + ' نتيجة';
      if (emptyEl) emptyEl.hidden = list.length > 0;
      var u = new URL(location.href);
      q ? u.searchParams.set('q', qEl.value.trim()) : u.searchParams.delete('q');
      cat ? u.searchParams.set('cat', cat) : u.searchParams.delete('cat');
      area ? u.searchParams.set('area', area) : u.searchParams.delete('area');
      sort !== 'name' ? u.searchParams.set('sort', sort) : u.searchParams.delete('sort');
      history.replaceState(null, '', u.toString());
    }

    var params = new URLSearchParams(location.search);
    if (params.get('q')) qEl.value = params.get('q');
    if (params.get('cat')) catEl.value = params.get('cat');
    if (params.get('area')) areaEl.value = params.get('area');
    if (params.get('sort')) sortEl.value = params.get('sort');

    fetch(src, { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (d) {
      data = d;
      render();
    }).catch(function () {
      countEl.textContent = 'تعذر تحميل القائمة';
    });

    [qEl, catEl, areaEl, sortEl].forEach(function (el) {
      el.addEventListener('input', render);
      el.addEventListener('change', render);
    });
    if (form) form.addEventListener('reset', function () { setTimeout(render, 0); });
  }

  /* ------------------------------ الحراسة ----------------------------- */
  function todayInMorocco() {
    try {
      return new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Casablanca' }).format(new Date());
    } catch (e) {
      return new Date().toISOString().slice(0, 10);
    }
  }

  function initGarde() {
    var box = document.querySelector('.gstate');
    if (!box) return;
    var BP = base();
    fetch(BP + '/garde.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (g) {
      var today = todayInMorocco();
      var ok = g && g.status === 'verified' && g.date === today && Array.isArray(g.pharmacies) && g.pharmacies.length;
      if (ok) {
        var rows = g.pharmacies.map(function (x) {
          var btn = x.phone ? '<a class="btn btn-ghost btn-sm" href="' + esc(telHref(x.phone)) + '">اتصال</a>' : '';
          return '<article class="biz"><h3>' + esc(x.name) + '</h3>' +
            (x.note ? '<p class="desc">' + esc(x.note) + '</p>' : '') +
            '<div class="biz-foot"><span class="addr">' + esc(x.address || '') + '</span>' +
            '<span class="actions">' + btn + '</span></div></article>';
        }).join('');
        box.innerHTML = '<h2>لائحة حراسة اليوم</h2><div class="notice">متحققة من ' +
          esc((g.sources || []).join('، ')) + ' · ' + esc(g.date) + '</div><div class="grid">' + rows + '</div>';
        return;
      }
      if (g && g.date) {
        var last = box.querySelector('.g-last');
        if (last) last.textContent = g.date;
      }
    }).catch(function () { /* تبقى الحالة المحايدة كما بُنيت */ });
  }

  /* ----------------------------- نموذج التواصل --------------------------- */
  function initSubmit() {
    var form = document.getElementById('submit-form');
    if (!form) return;
    var params = new URLSearchParams(location.search);
    if (params.get('fix')) {
      var m = document.getElementById('s-msg');
      if (m && !m.value) m.value = 'تصحيح بيانات: ' + (params.get('fix') === '1' ? '' : params.get('fix') + ' — ');
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var to = form.getAttribute('data-email') || '';
      var f = new FormData(form);
      var lines = [];
      f.forEach(function (v, k) {
        if (String(v).trim()) lines.push(k + ': ' + String(v).trim());
      });
      var subject = 'دليل تطوان — ' + (f.get('name') || 'طلب') ;
      var body = lines.join('\n') + '\n\n---\nأُرسل من صفحة «أضف نشاطك» في دليل تطوان.';
      location.href = 'mailto:' + to + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
      var ok = document.getElementById('submit-ok');
      if (ok) ok.hidden = false;
    });
  }


  /* ------------------------------ عدّاد النقرات ---------------------------- */
  function initCounter() {
    var ep = document.body.getAttribute('data-counter') || '';
    if (!ep) return;                       /* غير مفعّل: لا نرسل شيئا */
    var dnt = navigator.doNotTrack === '1' || window.doNotTrack === '1';
    if (dnt) return;
    document.addEventListener('click', function (e) {
      var a = e.target.closest ? e.target.closest('[data-evt]') : null;
      if (!a) return;
      var b = a.getAttribute('data-biz'), t = a.getAttribute('data-evt');
      if (!b || !t) return;
      var key = document.body.getAttribute('data-counter-key') || '';
      var body = JSON.stringify({ b: b, t: t, k: key });
      try {
        if (navigator.sendBeacon) {
          navigator.sendBeacon(ep.replace(/\/$/, '') + '/hit', new Blob([body], { type: 'text/plain;charset=UTF-8' }));
        } else {
          fetch(ep.replace(/\/$/, '') + '/hit', { method: 'POST', body: body, keepalive: true,
            headers: { 'content-type': 'text/plain;charset=UTF-8' } });
        }
      } catch (err) { /* العدّاد لا يعطّل الرابط أبدا */ }
    }, true);
  }

  function init() { initSearch(); initGarde(); initSubmit(); initCounter(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
