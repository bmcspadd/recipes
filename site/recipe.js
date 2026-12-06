(function () {
  var article = document.querySelector('article[data-slug]');
  var slug = article && article.getAttribute('data-slug');

  // --- storage that fails quietly (private mode, blocked, or wiped) ---
  function read(key) {
    try { return JSON.parse(localStorage.getItem(key) || '[]'); } catch (e) { return null; }
  }
  function write(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
  }

  // --- tap a step to mark it done ---
  document.querySelectorAll('.steps li').forEach(function (li) {
    li.addEventListener('click', function () { li.classList.toggle('done'); });
  });

  // --- keep the screen on while a recipe is open, where allowed ---
  if ('wakeLock' in navigator) {
    var lock = function () { navigator.wakeLock.request('screen').catch(function () {}); };
    lock();
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') lock();
    });
  }

  // --- recents and favorite star ---
  if (slug) {
    var recent = read('rp_recent');
    if (recent) {
      recent = [slug].concat(recent.filter(function (s) { return s !== slug; })).slice(0, 8);
      write('rp_recent', recent);
    }
    var star = document.querySelector('.bar .star');
    var favs = read('rp_favs');
    if (star && favs && write('rp_favs', favs)) {
      var paint = function () {
        var on = favs.indexOf(slug) !== -1;
        star.setAttribute('aria-pressed', on ? 'true' : 'false');
        star.textContent = on ? '★' : '☆';
      };
      star.hidden = false;
      paint();
      star.addEventListener('click', function () {
        favs = read('rp_favs') || [];
        var i = favs.indexOf(slug);
        if (i === -1) favs.unshift(slug); else favs.splice(i, 1);
        write('rp_favs', favs);
        paint();
      });
    }
  }

  // --- serving scaler ---
  var FRACTIONS = [[0, ''], [1 / 8, '1/8'], [1 / 4, '1/4'], [1 / 3, '1/3'], [3 / 8, '3/8'], [1 / 2, '1/2'],
                   [5 / 8, '5/8'], [2 / 3, '2/3'], [3 / 4, '3/4'], [7 / 8, '7/8'], [1, '']];
  function nice(v) {
    var whole = Math.floor(v + 1e-9), frac = v - whole, best = null;
    FRACTIONS.forEach(function (f) {
      var d = Math.abs(frac - f[0]);
      if (d < 0.03 && (!best || d < best.d)) best = { d: d, f: f };
    });
    if (!best) return String(Math.round(v * 100) / 100);
    if (best.f[0] === 1) return String(whole + 1);
    if (!best.f[1]) return String(whole);
    return (whole ? whole + ' ' : '') + best.f[1];
  }
  var qtys = document.querySelectorAll('.q[data-q]');
  var buttons = document.querySelectorAll('.scale button');
  var note = document.querySelector('.scalenote');
  if (!qtys.length) {
    var box = document.querySelector('.scale');
    if (box) box.hidden = true;
  }
  // "2 cans" -> "1 can" and back, for a unit word directly after the amount.
  var UNIT = /^(\s+)(cans?|packets?|bags?|slices?|cloves?|stalks?|cups?|pieces?|jars?|bottles?|sticks?|sprigs?|eggs?|lemons?|limes?|onions?)\b/i;
  function unitFor(el, value) {
    var node = el.nextSibling;
    if (!node || node.nodeType !== 3) return;
    if (el._rest === undefined) el._rest = node.nodeValue;
    if (value === null) { node.nodeValue = el._rest; return; }
    node.nodeValue = el._rest.replace(UNIT, function (all, space, word) {
      var single = word.replace(/s$/i, '');
      return space + (value > 1 ? single + 's' : single);
    });
  }
  qtys.forEach(function (el) { el.setAttribute('data-o', el.textContent); });
  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      var x = parseFloat(b.getAttribute('data-x'));
      buttons.forEach(function (o) { o.classList.toggle('on', o === b); });
      qtys.forEach(function (el) {
        if (x === 1) { el.textContent = el.getAttribute('data-o'); el.classList.remove('scaled'); unitFor(el, null); return; }
        var top = parseFloat(el.getAttribute('data-q')) * x;
        var text = nice(top);
        if (el.hasAttribute('data-q2')) { top = parseFloat(el.getAttribute('data-q2')) * x; text += ' to ' + nice(top); }
        unitFor(el, top);
        el.textContent = text;
        el.classList.add('scaled');
      });
      if (note) {
        note.hidden = x === 1;
        note.querySelector('b').textContent = b.textContent;
      }
    });
  });
})();
