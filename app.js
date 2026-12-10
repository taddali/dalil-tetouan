/* دليل تطوان — تطبيق صفحة واحدة يقرأ البيانات من businesses.json */
(function () {
  'use strict';

  var DATA = { businesses: [], categories: [], areas: [], offers: [], site: {} };
  var $app = document.getElementById('app');
  var DAYS = [['sun', 'الأحد'], ['mon', 'الاثنين'], ['tue', 'الثلاثاء'], ['wed', 'الأربعاء'], ['thu', 'الخميس'], ['fri', 'الجمعة'], ['sat', 'السبت']];

  /* ---------- أدوات ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function digits(p) { return String(p || '').replace(/[^\d+]/g, ''); }
  function intl(p) {
    var d = digits(p).replace(/^\+/, '');
    if (d.indexOf('212') === 0) d = '0' + d.slice(3);
    if (d.length === 10 && d.charAt(0) === '0') return d.slice(0, 4) + ' ' + d.slice(4, 6) + ' ' + d.slice(6, 8) + ' ' + d.slice(8);
    return p;
  }
  function wa(p) {
    var d = digits(p).replace(/^\+/, '');
    if (d.indexOf('212') === 0) return d;
    if (d.charAt(0) === '0') return '212' + d.slice(1);
    return d;
  }
  function icon(name) {
    var alias = { shop: 'shops', craft: 'crafts', store: 'shops', gym: 'sport', car: 'auto', it: 'tech' };
    name = alias[name] || name;
    var p = {
      pin: '<path d="M12 21s7-6.3 7-11a7 7 0 1 0-14 0c0 4.7 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
      phone: '<path d="M6.2 3h2.9l1.9 4.7-2.2 1.4a12.4 12.4 0 0 0 5.7 5.7l1.4-2.2L20.6 15v2.8a2.2 2.2 0 0 1-2.4 2.2A17.2 17.2 0 0 1 4 5.4 2.2 2.2 0 0 1 6.2 3z"/>',
      wa: '<path d="M12 3.2a8.8 8.8 0 0 0-7.5 13.4L3.2 21l4.5-1.2A8.8 8.8 0 1 0 12 3.2z"/><path d="M8.9 8.7c.3-.6 1-.6 1.2 0l.6 1.4-.8 1a5.2 5.2 0 0 0 2.2 2.2l1-.8 1.4.6c.6.3.6 1 0 1.2-1.6.8-3.4 0-4.8-1.4s-2.2-3.2-1.4-4.8z"/>',
      clock: '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.4V12l3.4 2"/>',
      search: '<circle cx="10.8" cy="10.8" r="6.8"/><path d="M20 20l-4.4-4.4"/>',
      globe: '<circle cx="12" cy="12" r="8.6"/><path d="M3.4 12h17.2M12 3.4c2.4 2.4 2.4 14.8 0 17.2M12 3.4c-2.4 2.4-2.4 14.8 0 17.2"/>',
      arrow: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
      check: '<path d="M20 6.5L9.2 17.3 4 12.1"/>',
      star: '<path d="M12 3.4l2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1L3.2 9.8l6.1-.9z"/>',
      coffee: '<path d="M4 9h11v5.5A4.5 4.5 0 0 1 10.5 19h-2A4.5 4.5 0 0 1 4 14.5z"/><path d="M15 10.6h2.1a2.3 2.3 0 0 1 0 4.6H15"/><path d="M4.6 21h11"/><path d="M8 6.4c0-1 1-1.3 1-2.4M11.4 6.4c0-1 1-1.3 1-2.4"/>',
      pharmacy: '<rect x="4.2" y="4.2" width="15.6" height="15.6" rx="4.4"/><path d="M12 8.3v7.4M8.3 12h7.4"/>',
      health: '<path d="M6.4 3v4a3 3 0 0 0 6 0V3"/><path d="M9.4 10v3.6a5.6 5.6 0 0 0 5.6 5.6 4 4 0 0 0 4-4v-2.6"/><circle cx="19" cy="10.4" r="2"/>',
      hotel: '<path d="M3.4 19V8.6"/><path d="M3.4 15h17.2v4"/><path d="M20.6 19v-3.6a3 3 0 0 0-3-3h-6.4V15"/><circle cx="7.6" cy="12.4" r="1.8"/>',
      shops: '<path d="M5.2 8h13.6l-1.1 11.1a1.7 1.7 0 0 1-1.7 1.5H8a1.7 1.7 0 0 1-1.7-1.5z"/><path d="M9 8V6.4a3 3 0 0 1 6 0V8"/>',
      services: '<path d="M14.6 4.2a4.6 4.6 0 0 0-5.9 5.9L3.6 15.2a2 2 0 0 0 0 2.8l1.4 1.4a2 2 0 0 0 2.8 0l5.1-5.1a4.6 4.6 0 0 0 5.9-5.9l-2.8 2.8-2.6-.7-.7-2.6z"/>',
      crafts: '<path d="M13 3l8 8-2.5 2.5-8-8z"/><path d="M10.5 5.5L3 13v3.5h3.5L14 8.9"/>',
      education: '<path d="M3 8.6L12 4l9 4.6-9 4.5z"/><path d="M6.6 10.9V16c0 1.7 2.4 3 5.4 3s5.4-1.3 5.4-3v-5.1"/><path d="M21 9.2v4.6"/>',
      beauty: '<circle cx="7" cy="7" r="2.6"/><circle cx="7" cy="17" r="2.6"/><path d="M9 8.8L20 18M9 15.2L20 6"/>',
      auto: '<path d="M6 16l1.6-5.4A2.4 2.4 0 0 1 9.9 9h4.2a2.4 2.4 0 0 1 2.3 1.6L18 16"/><path d="M4 16h16"/><circle cx="8" cy="17.6" r="1.7"/><circle cx="16" cy="17.6" r="1.7"/>',
      sport: '<path d="M4 9.2v5.6M20 9.2v5.6M7.2 7.6v8.8M16.8 7.6v8.8M7.2 12h9.6"/>',
      tech: '<rect x="3" y="5.4" width="18" height="11.2" rx="2.2"/><path d="M9 20h6M12 16.6V20"/><path d="M8 9.4h4M8 12.4h8"/>'
    }[name] || '<circle cx="12" cy="12" r="8.6"/>';
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + '</svg>';
  }
  function catOf(slug) { for (var i = 0; i < DATA.categories.length; i++) if (DATA.categories[i].slug === slug) return DATA.categories[i]; return null; }
  function bySlug(slug) { for (var i = 0; i < DATA.businesses.length; i++) if (DATA.businesses[i].slug === slug) return DATA.businesses[i]; return null; }
  function ranges(v) {
    if (!v) return [];
    var arr = Array.isArray(v) ? v : [v];
    return arr.map(function (r) {
      if (Array.isArray(r)) return [r[0], r[1]];
      return [r.open || r.from, r.close || r.to];
    }).filter(function (r) { return r[0] && r[1]; });
  }
  function toM(t) { var p = String(t).split(':'); return (+p[0]) * 60 + (+p[1] || 0); }
  function openNow(b) {
    var h = b.hours; if (!h) return null;
    var rs = ranges(h[DAYS[new Date().getDay()][0]]); if (!rs.length) return null;
    var now = new Date(), m = now.getHours() * 60 + now.getMinutes();
    for (var i = 0; i < rs.length; i++) {
      var om = toM(rs[i][0]), cm = toM(rs[i][1]); if (cm === 0 || cm <= om) cm = 1440;
      if (m >= om && m <= cm) return true;
    }
    return false;
  }
  function ltr(v, nw) { return '<bdi dir="ltr"' + (nw ? ' class="nw"' : '') + '>' + esc(v) + '</bdi>'; }
  function telHref(p) { return 'tel:' + digits(p); }
  function waHref(p, text) { return 'https://wa.me/' + wa(p) + (text ? '?text=' + encodeURIComponent(text) : ''); }

  /* ---------- بطاقات ---------- */
  function bizCard(b) {
    var c = catOf(b.cat), op = openNow(b);
    return '<article class="biz">' +
      '<div class="chips">' +
        (c ? '<a class="chip chip-cat" href="#/c/' + esc(c.slug) + '">' + icon(c.icon) + esc(c.name) + '</a>' : '') +
        (b.area ? '<span class="chip chip-area">' + icon('pin') + esc(b.area) + '</span>' : '') +
        (op === true ? '<span class="chip chip-open">مفتوح الآن</span>' : op === false ? '<span class="chip chip-closed">مغلق الآن</span>' : '') +
      '</div>' +
      '<h3><a href="#/b/' + esc(b.slug) + '">' + esc(b.name) + '</a></h3>' +
      (b.desc ? '<p class="desc">' + esc(b.desc) + '</p>' : '') +
      '<div class="biz-foot">' +
        '<span class="addr">' + icon('pin') + esc(b.address || 'تطوان') + '</span>' +
        '<span class="actions">' +
          (b.phone ? '<a class="btn btn-ghost btn-sm" href="' + telHref(b.phone) + '" aria-label="اتصل بـ ' + esc(b.name) + '">' + icon('phone') + '</a>' : '') +
          (b.phone ? '<a class="btn btn-wa btn-sm" href="' + waHref(b.phone, 'السلام عليكم، وصلت إلى ' + b.name + ' عبر دليل تطوان') + '" target="_blank" rel="noopener" aria-label="واتساب ' + esc(b.name) + '">' + icon('wa') + '</a>' : '') +
        '</span>' +
      '</div>' +
    '</article>';
  }
  function catCard(c) {
    return '<a class="cat" href="#/c/' + esc(c.slug) + '"><span class="ico">' + icon(c.icon) + '</span><span><b>' + esc(c.name) + '</b><small>' + (c.count || '') + ' نشاطا</small></span></a>';
  }

  /* ---------- الصفحات ---------- */
  function home() {
    var b = DATA.businesses, cats = DATA.categories;
    var recent = b.slice().sort(function (x, y) { return String(y.verified || '').localeCompare(String(x.verified || '')); }).slice(0, 6);
    var quick = cats.slice(0, 6).map(function (c) { return '<a href="#/c/' + esc(c.slug) + '">' + esc(c.name) + '</a>'; }).join('');
    return '<section class="hero">' +
        '<svg class="hero-art" viewBox="0 0 560 340" preserveAspectRatio="xMinYMax meet" aria-hidden="true">' +
          '<defs><linearGradient id="hg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".16"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient></defs>' +
          '<path d="M0 340V214c46-6 62-40 96-40s44 26 74 26 44-34 78-34 46 30 80 30 52-24 84-24 42 30 74 36 54 6 74 4v128z" fill="url(#hg)"/>' +
          '<g stroke="#ffffff" stroke-opacity=".22" fill="none" stroke-width="1.4">' +
            '<path d="M104 340v-52c0-13 10-23 23-23s23 10 23 23v52"/><path d="M168 340v-52c0-13 10-23 23-23s23 10 23 23v52"/>' +
            '<path d="M232 340v-64c0-13 10-23 23-23s23 10 23 23v64"/>' +
            '<path d="M296 340v-52c0-13 10-23 23-23s23 10 23 23v52"/><path d="M360 340v-52c0-13 10-23 23-23s23 10 23 23v52"/>' +
            '<path d="M96 340h300"/><path d="M104 264h23M168 264h23M232 253h23M296 264h23M360 264h23"/>' +
          '</g>' +
          '<g fill="#ffffff" fill-opacity=".1">' +
            '<rect x="424" y="188" width="34" height="152" rx="4"/><rect x="418" y="176" width="46" height="14" rx="4"/>' +
            '<circle cx="441" cy="170" r="9"/><rect x="439" y="148" width="4" height="16" rx="2"/>' +
          '</g>' +
          '<g stroke="#c99a3f" stroke-opacity=".5" fill="none" stroke-width="1.4"><path d="M424 214h34M424 250h34M424 286h34"/></g>' +
        '</svg>' +
        '<div class="wrap hero-in">' +
          '<span class="eyebrow">' + icon('check') + 'بيانات موثقة من مصادر معلنة</span>' +
          '<h1>كل أنشطة تطوان <em>وخدماتها</em></h1>' +
          '<p class="lead">دليل واحد يجمع مقهى الحي والطبيب والصيدلية والفندق والورشة. ابحث بالاسم أو التصنيف، ثم اتصل مباشرة أو راسل عبر واتساب.</p>' +
          '<form class="searchbar" id="hero-search" role="search">' +
            '<label class="sr-only" for="q">بحث</label>' +
            '<input id="q" name="q" type="search" placeholder="ابحث بالاسم أو الخدمة…">' +
            '<button class="btn btn-search" type="submit">' + icon('search') + '<span>بحث</span></button>' +
          '</form>' +
          '<ul class="hero-stats">' +
            '<li><b>' + b.length + '</b><span>نشاطا وخدمة</span></li>' +
            '<li><b>' + cats.length + '</b><span>تصنيفا رئيسيا</span></li>' +
            '<li><b>' + DATA.areas.length + '</b><span>منطقة مسجلة</span></li>' +
          '</ul>' +
          '<div class="quick">' + quick + '</div>' +
        '</div></section>' +
      '<div class="wrap">' +
        '<section class="section"><div class="section-head"><div><h2>تصفح حسب التصنيف</h2><p>من المقهى إلى العيادة، كل ما تحتاجه في المدينة.</p></div><a class="btn btn-ghost btn-sm" href="#/search">كل الأنشطة ' + icon('arrow') + '</a></div>' +
          '<div class="cats">' + cats.map(catCard).join('') + '</div></section>' +
        '<section class="section"><div class="section-head"><div><h2>أنشطة موثقة حديثا</h2><p>كل نشاط مرتبط بمصدره وتاريخ التحقق منه.</p></div></div>' +
          '<div class="grid">' + recent.map(bizCard).join('') + '</div></section>' +
        '<section class="section"><div class="panel" style="display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between">' +
          '<div><h2 style="margin:0 0 6px">عندك نشاط في تطوان؟</h2><p class="muted" style="margin:0">أضف نشاطك مجانا، وأرسل عروضك ليظهر في قسم العروض.</p></div>' +
          '<a class="btn btn-clay" href="#/submit">أضف نشاطك الآن ' + icon('arrow') + '</a>' +
        '</div></section>' +
      '</div>';
  }

  function search(params) {
    var q = (params.q || '').trim().toLowerCase(), cat = params.cat || '', area = params.area || '', sub = params.sub || '', open = params.open === '1', sort = params.sort || 'name';
    var list = DATA.businesses.filter(function (b) {
      if (cat && b.cat !== cat) return false;
      if (area && b.area !== area) return false;
      if (sub && b.sub !== sub) return false;
      if (open && openNow(b) !== true) return false;
      if (q) {
        var hay = [b.name, b.desc, b.sub, b.catName, b.area, b.address].join(' ').toLowerCase();
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
    list.sort(function (x, y) { return sort === 'verified' ? String(y.verified || '').localeCompare(String(x.verified || '')) : String(x.name).localeCompare(String(y.name), 'ar'); });
    var catOpts = DATA.categories.map(function (c) { return '<option value="' + esc(c.slug) + '"' + (c.slug === cat ? ' selected' : '') + '>' + esc(c.name) + ' (' + c.count + ')</option>'; }).join('');
    var areaOpts = DATA.areas.map(function (a) { return '<option value="' + esc(a) + '"' + (a === area ? ' selected' : '') + '>' + esc(a) + '</option>'; }).join('');
    var cur = catOf(cat); var subs = cur ? cur.subs : [];
    var subOpts = subs.map(function (s) { return '<option value="' + esc(s) + '"' + (s === sub ? ' selected' : '') + '>' + esc(s) + '</option>'; }).join('');
    return '<div class="wrap"><section class="section">' +
      '<div class="section-head"><div><h1>الأنشطة والخدمات</h1><p>' + DATA.businesses.length + ' نشاطا موثقا في تطوان</p></div></div>' +
      '<form class="filters" id="filters" role="search">' +
        '<div class="field full"><label for="fq">بحث</label><input id="fq" name="q" type="search" value="' + esc(params.q || '') + '" placeholder="اسم النشاط أو الخدمة"></div>' +
        '<div class="field"><label for="fcat">التصنيف</label><select id="fcat" name="cat"><option value="">كل التصنيفات</option>' + catOpts + '</select></div>' +
        '<div class="field"><label for="farea">المنطقة</label><select id="farea" name="area"><option value="">كل المناطق</option>' + areaOpts + '</select></div>' +
        '<div class="field"><label for="fsub">التخصص</label><select id="fsub" name="sub"' + (subs.length ? '' : ' disabled') + '><option value="">كل التخصصات</option>' + subOpts + '</select></div>' +
        '<div class="field"><label for="fsort">الترتيب</label><select id="fsort" name="sort"><option value="name"' + (sort === 'name' ? ' selected' : '') + '>أبجديا</option><option value="verified"' + (sort === 'verified' ? ' selected' : '') + '>الأحدث تحققا</option></select></div>' +
        '<div class="field" style="justify-content:flex-end"><label style="display:flex;gap:8px;align-items:center;color:var(--ink)"><input type="checkbox" id="fopen" name="open" value="1"' + (open ? ' checked' : '') + ' style="width:auto"> مفتوح الآن</label></div>' +
      '</form>' +
      '<div class="result-bar"><span aria-live="polite">' + list.length + ' نتيجة</span><span>' + (cat ? esc(catOf(cat) ? catOf(cat).name : '') : 'كل التصنيفات') + '</span></div>' +
      (list.length ? '<div class="grid">' + list.map(bizCard).join('') + '</div>' : '<div class="empty">' + icon('search') + '<p>لا نتائج مطابقة. جرّب كلمة أعم أو أزل بعض المرشحات.</p><a class="btn btn-ghost btn-sm" href="#/search">إعادة ضبط البحث</a></div>') +
    '</section></div>';
  }

  function business(slug) {
    var b = bySlug(slug);
    if (!b) return '<div class="wrap"><section class="section"><div class="empty"><h1>النشاط غير موجود</h1><p>قد يكون الرابط قديما.</p><a class="btn" href="#/search">كل الأنشطة</a></div></section></div>';
    var c = catOf(b.cat), op = openNow(b);
    var hoursRows = '';
    if (b.hours) {
      var todayKey = DAYS[new Date().getDay()][0];
      hoursRows = DAYS.map(function (d) {
        var rs = ranges(b.hours[d[0]]);
        var t = rs.length ? rs.map(function (r) { return r[0] + ' – ' + r[1]; }).join(' · ') : 'مغلق';
        return '<tr class="' + (d[0] === todayKey ? 'today' : '') + '"><th scope="row">' + d[1] + '</th><td class="num">' + (rs.length ? ltr(t) : esc(t)) + '</td></tr>';
      }).join('');
    }
    var related = DATA.businesses.filter(function (x) { return x.cat === b.cat && x.slug !== b.slug; }).slice(0, 3);
    var msg = 'السلام عليكم، وصلت إلى ' + b.name + ' عبر دليل تطوان';
    return '<div class="wrap"><div class="biz-page"><div>' +
      '<div class="biz-head"><div class="chips">' +
        (c ? '<a class="chip" href="#/c/' + esc(c.slug) + '">' + esc(c.name) + '</a>' : '') +
        (b.sub ? '<span class="chip">' + esc(b.sub) + '</span>' : '') +
        (b.area ? '<span class="chip">' + esc(b.area) + '</span>' : '') +
        (op === true ? '<span class="chip">مفتوح الآن</span>' : op === false ? '<span class="chip">مغلق الآن</span>' : '') +
      '</div><h1>' + esc(b.name) + '</h1>' +
      '<p class="addr-line" style="margin:0;color:#cfe0ea">' + esc(b.address || 'تطوان، المغرب') + '</p></div>' +
      '<div class="panel"><h2>عن النشاط</h2><p>' + esc(b.desc || 'لم يُسجل وصف لهذا النشاط بعد.') + '</p>' +
        '<dl class="kv">' +
          (c ? '<dt>التصنيف</dt><dd>' + esc(c.name) + (b.sub ? ' — ' + esc(b.sub) : '') + '</dd>' : '') +
          (b.area ? '<dt>المنطقة</dt><dd>' + esc(b.area) + '</dd>' : '') +
          '<dt>العنوان</dt><dd>' + esc(b.address || 'غير مسجل') + '</dd>' +
          (b.phone ? '<dt>الهاتف</dt><dd><a href="' + telHref(b.phone) + '">' + ltr(intl(b.phone), 1) + '</a></dd>' : '') +
          (b.website ? '<dt>الموقع</dt><dd><a href="' + esc(b.website) + '" target="_blank" rel="noopener nofollow">' + ltr(b.website.replace(/^https?:\/\//, '')) + '</a></dd>' : '') +
        '</dl></div>' +
      '<div class="panel" style="margin-top:12px"><h2>مواعيد العمل</h2>' +
        (hoursRows ? '<table class="hours"><caption style="position:absolute;inset-inline-start:-9999px">مواعيد العمل الأسبوعية</caption>' + hoursRows + '</table>' : '<p class="muted" style="margin:0">لم تُسجل مواعيد العمل. يفضل الاتصال قبل الزيارة.</p>') +
        (b.hoursText && !hoursRows ? '<p class="small muted" style="margin:8px 0 0">كما ورد في المصدر: ' + esc(b.hoursText) + '</p>' : '') + '</div>' +
      '<div class="panel" style="margin-top:12px"><h2>الموقع والمصدر</h2>' +
        '<p style="margin:0 0 10px">' + esc(b.address || b.area || '') + ((b.address || b.area) && String(b.address || b.area).indexOf('تطوان') === -1 ? '، تطوان، المغرب' : '') + '</p>' +
        '<a class="btn btn-ghost btn-sm" href="https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent((b.name + ' ' + (b.address || '') + ' تطوان').trim()) + '" target="_blank" rel="noopener">' + icon('pin') + ' افتح في خرائط جوجل</a>' +
        '<p class="small muted" style="margin:14px 0 0">المصدر: ' + (b.source ? '<a href="' + esc(b.source) + '" target="_blank" rel="noopener nofollow">' + ltr(b.source.replace(/^https?:\/\//, '')) + '</a>' : 'غير مسجل') + ' · تاريخ التحقق: ' + ltr(b.verified || 'غير مسجل', 1) + '</p>' +
      '</div>' +
      (related.length ? '<div class="section"><div class="section-head"><h2>أنشطة مشابهة</h2></div><div class="grid">' + related.map(bizCard).join('') + '</div></div>' : '') +
    '</div><aside class="side">' +
      '<div class="panel contact-card"><h3>تواصل مباشرة</h3>' +
        (b.phone ? '<a class="btn btn-wa" href="' + waHref(b.phone, msg) + '" target="_blank" rel="noopener">' + icon('wa') + ' واتساب</a>' : '') +
        (b.phone ? '<a class="btn btn-ghost" href="' + telHref(b.phone) + '">' + icon('phone') + ' اتصال</a>' : '<p class="small muted" style="margin:0">لا يوجد رقم معلن لهذا النشاط.</p>') +
        (b.website ? '<a class="btn btn-ghost" href="' + esc(b.website) + '" target="_blank" rel="noopener nofollow">' + icon('globe') + ' الموقع الرسمي</a>' : '') +
        '<a class="btn btn-ghost btn-sm" href="#/submit">أبلغ عن تصحيح في البيانات</a>' +
      '</div>' +
      '<div class="panel"><h3>سياسة البيانات</h3><p class="small muted" style="margin:0">كل معلومة هنا مأخوذة من مصدر معلن للنشاط ومؤرخة. الخانة غير المتوفرة تُترك فارغة بدل التخمين. يمكن لصاحب النشاط طلب تصحيح أو حذف بياناته في أي وقت.</p></div>' +
    '</aside></div></div>';
  }

  function offers() {
    var o = DATA.offers || [];
    function card(x, sample) {
      var b = bySlug(x.slug) || {};
      return '<article class="offer-card' + (sample ? ' offer-sample' : '') + '">' +
        '<div class="offer-ribbon">' + esc(x.discount || 'عرض') + '</div>' +
        '<div class="offer-body">' +
          (sample ? '<span class="offer-badge">نموذج توضيحي</span>' : '') +
          '<h3>' + esc(x.title || 'عنوان العرض') + '</h3>' +
          '<p>' + esc(x.text || 'وصف مختصر لما يشمله العرض وشروطه.') + '</p>' +
          '<ul class="offer-meta">' +
            '<li>' + icon('pin') + esc(x.business || b.name || 'اسم النشاط') + '</li>' +
            '<li>' + icon('clock') + esc(x.until || 'ينتهي في تاريخ محدد') + '</li>' +
          '</ul>' +
          (sample ? '' : '<a class="btn btn-sm" href="#/b/' + esc(x.slug) + '">تفاصيل النشاط ' + icon('arrow') + '</a>') +
        '</div>' +
      '</article>';
    }
    return '<div class="wrap"><section class="section">' +
      '<div class="section-head"><div><h1>العروض والتخفيضات</h1><p>عروض الأنشطة المشاركة في الدليل، بشروط واضحة وتاريخ انتهاء.</p></div><a class="btn btn-ghost btn-sm" href="#/submit">أرسل عرضك</a></div>' +
      (o.length ? '<div class="offers-grid">' + o.map(function (x) { return card(x, false); }).join('') + '</div>' : '') +
      '<div class="offers-grid">' + card({}, true) + '</div>' +
      '<p class="small muted" style="margin-top:14px">لا توجد عروض منشورة بعد. البطاقة أعلاه نموذج لشكل العرض على الموقع؛ أرسل عرض نشاطك من صفحة «أضف نشاطك» وننشره بعد التحقق.</p>' +
      '<div class="panel" style="margin-top:18px;display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between">' +
        '<div><h2 style="margin:0 0 4px">عندك عرض لعملائك؟</h2><p class="muted" style="margin:0">نشر العرض مجاني للأنشطة المدرجة في الدليل.</p></div>' +
        '<a class="btn btn-clay" href="#/submit">أرسل عرضك ' + icon('arrow') + '</a>' +
      '</div>' +
    '</section></div>';
  }

  function submit() {
    var catOpts = DATA.categories.map(function (c) { return '<option value="' + esc(c.name) + '">' + esc(c.name) + '</option>'; }).join('');
    var areaOpts = DATA.areas.map(function (a) { return '<option value="' + esc(a) + '">' + esc(a) + '</option>'; }).join('');
    return '<div class="wrap"><section class="section" style="max-width:760px">' +
      '<h1>أضف نشاطك إلى دليل تطوان</h1>' +
      '<p class="muted">الإضافة مجانية. نراجع البيانات وننشرها بعد التحقق، ونرسل لك رابط صفحتك.</p>' +
      '<form class="form panel" id="add-form">' +
        '<div class="row"><div class="field"><label for="n">اسم النشاط *</label><input id="n" name="name" required></div>' +
        '<div class="field"><label for="c">التصنيف *</label><select id="c" name="cat" required><option value="">اختر</option>' + catOpts + '</select></div></div>' +
        '<div class="row"><div class="field"><label for="a">المنطقة</label><select id="a" name="area"><option value="">اختر</option>' + areaOpts + '</select></div>' +
        '<div class="field"><label for="ad">العنوان</label><input id="ad" name="address" placeholder="الشارع والرقم"></div></div>' +
        '<div class="row"><div class="field"><label for="p">رقم التواصل *</label><input id="p" name="phone" required inputmode="tel" placeholder="06XXXXXXXX"></div>' +
        '<div class="field"><label for="w">الموقع الإلكتروني</label><input id="w" name="website" inputmode="url" placeholder="https://"></div></div>' +
        '<div class="row"><div class="field"><label for="h">مواعيد العمل</label><input id="h" name="hours" placeholder="مثال: 9:00 – 19:00، الأحد مغلق"></div>' +
        '<div class="field"><label for="d">وصف مختصر</label><input id="d" name="desc" placeholder="ماذا تقدم؟"></div></div>' +
        '<button class="btn btn-clay" type="submit">' + icon('wa') + ' أرسل الطلب عبر واتساب</button>' +
        '<p class="form-note">يُفتح واتساب برسالة جاهزة تحتوي بياناتك، ترسلها بضغطة واحدة. عند ربط قاعدة بيانات Supabase تُحفظ الطلبات في لوحة التحكم مباشرة.</p>' +
      '</form></section></div>';
  }

  function about() {
    return '<div class="wrap"><section class="section" style="max-width:800px">' +
      '<h1>عن دليل تطوان</h1>' +
      '<p>دليل مستقل يجمع أنشطة وخدمات مدينة تطوان في مكان واحد: مقاهي ومطاعم، صيدليات وعيادات، فنادق، متاجر، ورشات وحرف، تعليم وتكوين، وجمال وعناية. الهدف أن يجد ساكن المدينة أو زائرها ما يحتاجه بسرعة، وأن يجد صاحب النشاط مكانا مجانيا يعرّف به بنشاطه.</p>' +
      '<h2>سياسة البيانات</h2><ul>' +
        '<li>كل صف مرتبط بمصدر معلن وتاريخ تحقق، ويظهر الرابط في صفحة النشاط.</li>' +
        '<li>لا ننشر معلومة غير موجودة في المصدر: الخانة غير المتوفرة تبقى فارغة بدل التخمين.</li>' +
        '<li>لا نجمع أرقاما شخصية: الأرقام المنشورة هي أرقام تجارية معلنة للنشاط.</li>' +
        '<li>يمكن لأي نشاط طلب تصحيح أو حذف بياناته في أي وقت، ونعالج الطلب في أقرب وقت.</li>' +
      '</ul>' +
      '<h2>كيف يعمل الموقع</h2><p>الموقع سريع وخفيف، ويعرض البيانات من ملف واحد. لوحة تحكم إدارية بقاعدة بيانات Supabase مجانية قيد التجهيز: إضافة وتعديل الأنشطة، مراجعة الطلبات، ونشر العروض، مع إحصائيات المشاهدات ونقرات التواصل.</p>' +
      '<p><a class="btn" href="#/submit">أضف نشاطك</a></p>' +
    '</section></div>';
  }

  /* ---------- التوجيه ---------- */
  function parseHash() {
    var h = location.hash.replace(/^#\/?/, '');
    var qIdx = h.indexOf('?');
    var path = qIdx === -1 ? h : h.slice(0, qIdx);
    var params = {};
    if (qIdx !== -1) {
      h.slice(qIdx + 1).split('&').forEach(function (kv) {
        if (!kv) return; var p = kv.split('='); params[decodeURIComponent(p[0])] = decodeURIComponent((p[1] || '').replace(/\+/g, ' '));
      });
    }
    return { path: path, params: params };
  }
  function goSearch(params) {
    var qs = Object.keys(params).filter(function (k) { return params[k]; }).map(function (k) { return k + '=' + encodeURIComponent(params[k]); }).join('&');
    location.hash = '#/search' + (qs ? '?' + qs : '');
  }
  function render() {
    var r = parseHash(), seg = r.path.split('/'), html;
    if (!r.path) html = home();
    else if (seg[0] === 'search') html = search(r.params);
    else if (seg[0] === 'b' && seg[1]) html = business(seg[1]);
    else if (seg[0] === 'c' && seg[1]) html = search(Object.assign({}, r.params, { cat: seg[1] }));
    else if (seg[0] === 'offers') html = offers();
    else if (seg[0] === 'submit') html = submit();
    else if (seg[0] === 'about') html = about();
    else html = '<div class="wrap"><section class="section"><div class="empty"><h1>الصفحة غير موجودة</h1><a class="btn" href="#/">الرئيسية</a></div></section></div>';
    $app.innerHTML = html;
    window.scrollTo({ top: 0, behavior: 'auto' });
    wire(r);
  }
  function wire(r) {
    var hs = document.getElementById('hero-search');
    if (hs) hs.addEventListener('submit', function (e) { e.preventDefault(); goSearch({ q: hs.q.value.trim() }); });
    var f = document.getElementById('filters');
    if (f) {
      f.addEventListener('submit', function (e) { e.preventDefault(); goSearch({ q: f.q.value.trim(), cat: f.cat.value, area: f.area.value, sub: f.sub ? f.sub.value : '', open: f.open.checked ? '1' : '', sort: f.sort.value }); });
      f.addEventListener('change', function (e) { if (e.target.name === 'cat' || e.target.name === 'area' || e.target.name === 'sort' || e.target.name === 'open') { f.dispatchEvent(new Event('submit')); } });
    }
    var af = document.getElementById('add-form');
    if (af) af.addEventListener('submit', function (e) {
      e.preventDefault();
      var d = new FormData(af);
      var lines = ['طلب إضافة نشاط إلى دليل تطوان', '', 'الاسم: ' + (d.get('name') || ''), 'التصنيف: ' + (d.get('cat') || ''), 'المنطقة: ' + (d.get('area') || ''), 'العنوان: ' + (d.get('address') || ''), 'الهاتف: ' + (d.get('phone') || ''), 'الموقع: ' + (d.get('website') || ''), 'المواعيد: ' + (d.get('hours') || ''), 'الوصف: ' + (d.get('desc') || '')];
      var num = (DATA.site && DATA.site.whatsapp) || '';
      if (num) { window.open('https://wa.me/' + wa(num) + '?text=' + encodeURIComponent(lines.join('\n')), '_blank', 'noopener'); return; }
      var mail = (DATA.site && DATA.site.email) || '';
      if (mail) { location.href = 'mailto:' + mail + '?subject=' + encodeURIComponent('طلب إضافة نشاط') + '&body=' + encodeURIComponent(lines.join('\n')); return; }
      alert('تعذر إرسال الطلب الآن. أعد المحاولة لاحقا.');
    });
  }

  /* ---------- الإقلاع ---------- */
  fetch('businesses.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (d) {
    DATA.businesses = d.businesses || (Array.isArray(d) ? d : []);
    DATA.categories = d.categories || [];
    DATA.areas = d.areas || [];
    DATA.offers = d.offers || [];
    DATA.site = d.site || {};
    var y = document.getElementById('year'); if (y) y.textContent = new Date().getFullYear();
    var waA = document.getElementById('foot-wa'), mailA = document.getElementById('foot-mail');
    if (DATA.site.whatsapp) waA.href = 'https://wa.me/' + wa(DATA.site.whatsapp);
    else waA.style.display = 'none';
    if (DATA.site.email) mailA.href = 'mailto:' + DATA.site.email; else mailA.style.display = 'none';
    window.addEventListener('hashchange', render);
    render();
  }).catch(function (err) {
    $app.innerHTML = '<div class="wrap"><p class="alert">تعذر تحميل بيانات الدليل. أعد تحميل الصفحة.</p></div>';
    console.error(err);
  });
})();
