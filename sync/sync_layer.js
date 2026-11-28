  /* --- одна комната на двоих -------------------------------------------------
     Отметки лежат в маленьком хранилище на Cloudflare (worker /api/marks).
     Ссылка с ?room=код включает обмен: страница раз в 8 секунд спрашивает
     чужое и отдаёт своё. Снятие отметки — тоже изменение, поэтому оно доезжает.
     Чья правка ключа последняя, решает время сервера, а не часы ноутбука. */
  var SYNC = (function () {
    var API = '__SYNC_API__';
    var DEFAULT_ROOM = '__DEFAULT_ROOM__';
    var RAW = localStorage.setItem.bind(localStorage);
    // код комнаты, под которым страницу открывали раньше; ведёт в ту же комнату, что и все,
    // иначе два открытых адреса копят две разные истории отметок
    var ALIAS = { '412': 'lantern' };
    var ROOM = (function () {
      var m = /[?&]room=([a-z0-9._-]{1,32})/i.exec(location.search);
      var v = m ? m[1] : '';
      if (!v) { try { v = localStorage.getItem(KEY + '.room.v2') || ''; } catch (e) {} }
      if (!v && DEFAULT_ROOM.indexOf('__') !== 0) v = DEFAULT_ROOM;
      v = (v || '').toLowerCase();
      return ALIAS[v] || v;
    })();
    if (!ROOM || !API) return { on: false, room: '' };

    var TSKEY = KEY + '.ts', ts = {};
    try { ts = JSON.parse(localStorage.getItem(TSKEY) || '{}') || {}; } catch (e) { ts = {} }
    var pending = {}, timer = 0, busy = false, fails = 0, firstOk = false;

    function saveTs() { try { RAW.call(localStorage, TSKEY, JSON.stringify(ts)); } catch (e) {} }
    function setOf(str) { try { return new Set(JSON.parse(str || '[]')); } catch (e) { return new Set() } }
    function localSet() { return setOf(localStorage.getItem(KEY)); }

    // любая запись набора — это правки: сравниваем до и после
    var raw = localStorage.setItem;
    localStorage.setItem = function (k, v) {
      if (k !== KEY) return raw.call(localStorage, k, v);
      var before = setOf(localStorage.getItem(KEY)), after = setOf(v), now = Date.now();
      after.forEach(function (x) { if (!before.has(x)) { pending[x] = 1; ts[x] = now; } });
      before.forEach(function (x) { if (!after.has(x)) { pending[x] = 0; ts[x] = now; } });
      raw.call(localStorage, k, v);
      saveTs(); queue();
    };

    function queue() { if (timer) return; timer = setTimeout(function () { timer = 0; push(); }, 700); }

    function push() {
      var ops = pending, n = 0;
      for (var k in ops) n++;
      if (!n) return;
      pending = {};
      busy = true;
      fetch(API, { method: 'POST', headers: { 'content-type': 'application/json' },
                   body: JSON.stringify({ room: ROOM, ops: ops }) })
        .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
        .then(function (d) { busy = false; fails = 0; status(true); merge(d.marks); })
        .catch(function () {
          busy = false; fails++;
          for (var x in ops) if (!(x in pending)) pending[x] = ops[x];
          status(false);
          setTimeout(push, Math.min(30000, 2000 * fails));
        });
    }

    function pull() {
      if (busy) return;
      fetch(API + '?room=' + encodeURIComponent(ROOM) + '&t=' + Date.now(), { cache: 'no-store' })
        .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
        .then(function (d) {
          fails = 0; status(true); merge(d.marks);
          // то, что отмечено до первой встречи с комнатой, уезжает наверх один раз
          if (!firstOk) { firstOk = true; publishLocal(d.marks || {}); }
        })
        .catch(function () { fails++; status(false); });
    }

    function publishLocal(marks) {
      var cur = localSet(), add = false;
      cur.forEach(function (k) { if (!marks[k]) { pending[k] = 1; add = true; } });
      if (add) queue();
    }

    function merge(marks) {
      if (!marks) return;
      var cur = localSet(), changed = false;
      Object.keys(marks).forEach(function (k) {
        var v = marks[k] || [], t = v[0] || 0, on = v[1] ? 1 : 0;
        if (!(t > (ts[k] || 0))) return;
        ts[k] = t;
        if (on && !cur.has(k)) { cur.add(k); changed = true; }
        else if (!on && cur.has(k)) { cur.delete(k); changed = true; }
      });
      saveTs();
      if (!changed) return;
      RAW.call(localStorage, KEY, JSON.stringify([...cur]));
      done = new Set(cur);
      if (typeof paint === 'function') paint(); else if (typeof repaint === 'function') repaint();
    }

    function status(ok) {
      var el = document.getElementById('syncst');
      if (!el) {
        var host = document.querySelector('.bar .count') || document.querySelector('.bar');
        if (!host || !host.parentNode) return;
        el = document.createElement('span');
        el.id = 'syncst';
        host.parentNode.insertBefore(el, host.nextSibling);
      }
      el.className = 'syncst' + (ok ? ' on' : '');
      el.textContent = (ok ? '' : 'нет связи · ') + 'комната ' + ROOM;
      el.title = ok ? 'Отметки общие: правки видны на второй машине'
                    : 'Сервер отметок молчит — правки пока живут только здесь';
    }

    // ссылки между страницами обязаны нести код комнаты, иначе она потеряется
    function fixLinks() {
      var as = document.querySelectorAll('a[href]');
      for (var i = 0; i < as.length; i++) {
        var a = as[i], h = a.getAttribute('href') || '';
        if (!/^(index|map)\.html/.test(h) || /[?&]room=/.test(h)) continue;
        a.setAttribute('href', h + (h.indexOf('?') < 0 ? '?' : '&') + 'room=' + ROOM);
      }
    }

    try { localStorage.setItem(KEY + '.room.v2', ROOM); } catch (e) {}
    fixLinks();
    pull();
    setInterval(function () { if (!document.hidden) pull(); }, 8000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) pull(); });
    window.addEventListener('online', function () { pull(); });
    window.addEventListener('focus', function () { pull(); });
    return { on: true, room: ROOM };
  })();
