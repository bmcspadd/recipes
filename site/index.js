(function () {
  var data = JSON.parse(document.getElementById('idx').textContent);
  var QUICK = window.QUICK_MINUTES || 30;
  var grid = document.getElementById('grid');
  var input = document.getElementById('q');
  var count = document.getElementById('count');
  var empty = document.getElementById('empty');
  var tiles = {};
  grid.querySelectorAll('.tile').forEach(function (t) { tiles[t.getAttribute('data-slug')] = t; });

  // ---------- search ----------
  function norm(s) {
    s = String(s || '').toLowerCase();
    if (s.normalize) s = s.normalize('NFD').replace(/[̀-ͯ]/g, '');
    return s.replace(/[^a-z0-9]+/g, ' ').trim();
  }
  function words(s) { s = norm(s); return s ? s.split(' ') : []; }
  data.forEach(function (d) {
    d.tw = words(d.t);
    d.cw = words(d.c + ' ' + d.g.join(' '));
    d.iw = words(d.i);
  });

  // True when a and b differ by at most one insert, delete or substitution.
  function near(a, b) {
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > 1) return false;
    var i = 0, j = 0, edits = 0;
    while (i < la && j < lb) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++edits > 1) return false;
      if (la > lb) i++; else if (lb > la) j++; else { i++; j++; }
    }
    return edits + (la - i) + (lb - j) <= 1;
  }
  // How well one typed word matches a list of words: 0 (no) to 1.2 (exact).
  function hit(tok, list, fuzzy) {
    var best = 0;
    for (var k = 0; k < list.length; k++) {
      var w = list[k], s = 0;
      if (w === tok) s = 1.2;
      else if (w.indexOf(tok) === 0) s = 1;
      else if (w.length >= 3 && tok.indexOf(w) === 0 && tok.length - w.length <= 2) s = 0.9;
      else if (fuzzy && tok.length >= 4 && (near(tok, w) || near(tok, w.slice(0, tok.length)))) s = 0.5;
      if (s > best) best = s;
    }
    return best;
  }
  function tokenScore(d, tok, fuzzy) {
    return Math.max(100 * hit(tok, d.tw, fuzzy), 60 * hit(tok, d.cw, fuzzy), 30 * hit(tok, d.iw, fuzzy));
  }
  function search(list, query) {
    var toks = words(query);
    if (!toks.length) return list.map(function (d) { return { d: d, score: 0 }; });
    // Typo tolerance only kicks in for a word that matches nothing as typed.
    var fuzzy = toks.map(function (tok) {
      return !data.some(function (d) { return tokenScore(d, tok, false) > 0; });
    });
    var out = [];
    list.forEach(function (d) {
      var total = 0;
      for (var k = 0; k < toks.length; k++) {
        var s = tokenScore(d, toks[k], fuzzy[k]);
        if (!s) return;
        total += s;
      }
      out.push({ d: d, score: total });
    });
    out.sort(function (a, b) { return b.score - a.score || (a.d.t < b.d.t ? -1 : 1); });
    return out;
  }

  // ---------- filters ----------
  var cat = '';
  var filters = {};
  function passes(d) {
    if (cat && d.c !== cat) return false;
    for (var f in filters) {
      if (f === 'quick') { if (!(d.m > 0 && d.m <= QUICK)) return false; }
      else if (d.g.indexOf(f.slice(4)) === -1) return false;
    }
    return true;
  }
  var results = [];
  function apply() {
    var query = input.value;
    var active = !!(norm(query) || cat || Object.keys(filters).length);
    results = search(data.filter(passes), query);
    if (!norm(query) && storageOK) {
      // Not searching: favorites lead, the rest stay alphabetical.
      var lead = read('rp_favs') || [];
      results.sort(function (a, b) {
        return (lead.indexOf(b.d.s) !== -1) - (lead.indexOf(a.d.s) !== -1) || (a.d.t < b.d.t ? -1 : 1);
      });
    }
    var shown = {};
    results.forEach(function (r) {
      var t = tiles[r.d.s];
      shown[r.d.s] = true;
      t.hidden = false;
      grid.appendChild(t);
    });
    for (var s in tiles) if (!shown[s]) tiles[s].hidden = true;
    empty.hidden = results.length > 0;
    var n = results.length;
    count.textContent = !active ? 'All recipes'
      : norm(query) ? n + (n === 1 ? ' result' : ' results') + ' for “' + query.trim() + '”'
      : n + (n === 1 ? ' recipe' : ' recipes');
    count.hidden = n === 0;
    renderShelves(active);
  }
  // One clear winner: the only result, or a title match well ahead of the rest.
  function clearWinner() {
    if (!norm(input.value) || !results.length) return null;
    if (results.length === 1) return results[0].d;
    if (results[0].score >= 100 && results[0].score >= 2 * results[1].score) return results[0].d;
    return null;
  }

  input.addEventListener('input', apply);
  input.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Enter') return;
    var d = clearWinner();
    if (d) location.href = d.u; else input.blur();
  });
  document.getElementById('cats').addEventListener('click', function (ev) {
    var b = ev.target.closest('.chip');
    if (!b) return;
    cat = b.getAttribute('data-cat');
    this.querySelectorAll('.chip').forEach(function (c) { c.classList.toggle('on', c === b); });
    apply();
  });
  document.getElementById('filters').addEventListener('click', function (ev) {
    var b = ev.target.closest('.chip');
    if (!b) return;
    var f = b.getAttribute('data-f');
    if (filters[f]) delete filters[f]; else filters[f] = true;
    b.classList.toggle('on', !!filters[f]);
    apply();
  });
  document.getElementById('clear').addEventListener('click', function () {
    input.value = ''; cat = ''; filters = {};
    document.querySelectorAll('.chip').forEach(function (c) {
      c.classList.toggle('on', c.getAttribute('data-cat') === '');
    });
    apply();
  });

  // ---------- favorites and recents (only if the browser keeps storage) ----------
  function read(key) {
    try { return JSON.parse(localStorage.getItem(key) || '[]'); } catch (e) { return null; }
  }
  function write(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
  }
  var storageOK = (function () { var f = read('rp_favs'); return !!f && write('rp_favs', f); })();

  function paintStars() {
    var favs = read('rp_favs') || [];
    grid.querySelectorAll('.tile').forEach(function (t) {
      var star = t.querySelector('.star');
      var on = favs.indexOf(t.getAttribute('data-slug')) !== -1;
      star.hidden = !storageOK;
      star.setAttribute('aria-pressed', on ? 'true' : 'false');
      star.textContent = on ? '★' : '☆';
    });
  }
  function shelf(id, slugs, hide) {
    var box = document.getElementById(id), row = box.querySelector('.row');
    slugs = slugs.filter(function (s) { return tiles[s]; });
    row.textContent = '';
    slugs.forEach(function (s) {
      var copy = tiles[s].cloneNode(true);
      copy.hidden = false;
      row.appendChild(copy);
    });
    box.hidden = hide || !slugs.length;
  }
  // Shelves only earn their space once the collection no longer fits on one screen.
  var SHELF_MIN = 9;
  function renderShelves(hide) {
    if (!storageOK) return;
    if (data.length < SHELF_MIN) hide = true;
    var favs = read('rp_favs') || [];
    shelf('favs', favs, hide);
    shelf('recent', (read('rp_recent') || []).filter(function (s) { return favs.indexOf(s) === -1; }).slice(0, 6), hide);
  }
  grid.addEventListener('click', function (ev) {
    var star = ev.target.closest('.star');
    if (!star) return;
    var slug = star.parentNode.getAttribute('data-slug');
    var favs = read('rp_favs') || [];
    var i = favs.indexOf(slug);
    if (i === -1) favs.unshift(slug); else favs.splice(i, 1);
    write('rp_favs', favs);
    paintStars();
    apply();
  });

  // ---------- voice search (only where Safari offers speech recognition) ----------
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  var mic = document.getElementById('mic');
  if (SR) {
    mic.hidden = false;
    var rec = null;
    mic.addEventListener('click', function () {
      if (rec) { rec.stop(); return; }
      try {
        rec = new SR();
        rec.lang = 'en-US';
        rec.interimResults = true;
        rec.onresult = function (ev) {
          var last = ev.results[ev.results.length - 1];
          input.value = last[0].transcript.replace(/[.?!]+$/, '');
          apply();
          if (last.isFinal) {
            var d = clearWinner();
            if (d) location.href = d.u;
          }
        };
        rec.onend = rec.onerror = function () { rec = null; mic.classList.remove('on'); };
        mic.classList.add('on');
        rec.start();
      } catch (e) { rec = null; mic.classList.remove('on'); }
    });
  }

  // ---------- start ----------
  // A link like ?q=chili opens the recipe directly when there is one clear match.
  var asked = '';
  try { asked = new URLSearchParams(location.search).get('q') || ''; } catch (e) {}
  if (asked) input.value = asked;
  paintStars();
  apply();
  if (asked) {
    var d = clearWinner();
    if (d) { location.replace(d.u); return; }
  }
  // Coming back from a recipe: refresh shelves and keep whatever was typed.
  window.addEventListener('pageshow', function (ev) { if (ev.persisted) { paintStars(); apply(); } });
})();
