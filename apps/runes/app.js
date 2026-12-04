(function (root, factory) {
  'use strict';
  var api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  } else if (root.document) {
    if (root.document.readyState === 'loading') {
      root.document.addEventListener('DOMContentLoaded', function () {
        api.mount(root.document, root.crypto);
      }, { once: true });
    } else {
      api.mount(root.document, root.crypto);
    }
  }
})(typeof globalThis === 'object' ? globalThis : this, function () {
  'use strict';

  var UINT32_RANGE = 0x100000000;

  // Rejection sampling gives every remaining rune the same probability.
  function randomIndex(size, cryptoSource) {
    if (!Number.isSafeInteger(size) || size < 1 || size > UINT32_RANGE) {
      throw new RangeError('The draw pool must contain a valid number of runes.');
    }
    if (!cryptoSource || typeof cryptoSource.getRandomValues !== 'function') {
      throw new Error('Secure randomness is unavailable.');
    }
    var limit = Math.floor(UINT32_RANGE / size) * size;
    var value = new Uint32Array(1);
    do {
      cryptoSource.getRandomValues(value);
    } while (value[0] >= limit);
    return value[0] % size;
  }

  function drawRunes(runes, count, cryptoSource) {
    if (!Array.isArray(runes) || !Number.isInteger(count) || count < 1 || count > runes.length) {
      throw new RangeError('Choose a valid reading size.');
    }
    var remaining = runes.slice();
    var drawn = [];
    for (var i = 0; i < count; i += 1) {
      drawn.push(remaining.splice(randomIndex(remaining.length, cryptoSource), 1)[0]);
    }
    return drawn;
  }

  function validateRunes(runes) {
    if (!Array.isArray(runes) || runes.length !== 24) {
      throw new Error('The reference must contain 24 runes.');
    }
    var ids = new Set();
    var glyphs = new Set();
    runes.forEach(function (rune) {
      ['id', 'name', 'glyph', 'keyword', 'meaning', 'reflection'].forEach(function (field) {
        if (typeof rune[field] !== 'string' || !rune[field].trim()) {
          throw new Error('A rune reference field is missing.');
        }
      });
      if (!/^[a-z][a-z0-9-]*$/.test(rune.id) || Array.from(rune.glyph).length !== 1 ||
          rune.glyph.codePointAt(0) < 0x16A0 || rune.glyph.codePointAt(0) > 0x16FF ||
          ids.has(rune.id) || glyphs.has(rune.glyph)) {
        throw new Error('The rune reference contains an invalid or repeated entry.');
      }
      ids.add(rune.id);
      glyphs.add(rune.glyph);
    });
    return runes;
  }

  function element(document, tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function renderReading(document, container, drawn) {
    var positions = drawn.length === 1 ? ['A focus for reflection'] : ['Past', 'Present', 'Possible path'];
    var fragment = document.createDocumentFragment();
    drawn.forEach(function (rune, index) {
      var card = element(document, 'article', 'rune-result');
      var label = element(document, 'p', 'rune-position', positions[index]);
      var glyph = element(document, 'span', 'rune-glyph rune-result-glyph', rune.glyph);
      glyph.setAttribute('aria-hidden', 'true');
      var title = element(document, 'h5', 'rune-result-name', rune.name);
      var keyword = element(document, 'p', 'rune-keyword', rune.keyword);
      var meaning = element(document, 'p', 'rune-meaning', rune.meaning);
      var question = element(document, 'p', 'rune-question', rune.reflection);
      var link = element(document, 'a', 'rune-reference-link', 'Read about ' + rune.name);
      link.setAttribute('href', '#rune-' + rune.id);
      [label, glyph, title, keyword, meaning, question, link].forEach(function (node) { card.appendChild(node); });
      fragment.appendChild(card);
    });
    container.replaceChildren(fragment);
    container.dataset.count = String(drawn.length);
  }

  function mount(document, cryptoSource) {
    var widget = document.querySelector('[data-rune-reader]');
    if (!widget || widget.dataset.ready === 'true') return;
    var form = widget.querySelector('[data-rune-form]');
    var button = widget.querySelector('[data-rune-draw]');
    var clear = widget.querySelector('[data-rune-clear]');
    var resultRegion = widget.querySelector('[data-rune-reading]');
    var results = widget.querySelector('[data-rune-results]');
    var announcement = widget.querySelector('[data-rune-status]');
    var summary = widget.querySelector('[data-rune-summary]');
    var dataElement = document.getElementById('rune-data');
    if (!form || !button || !clear || !resultRegion || !results || !announcement || !summary || !dataElement) return;

    var runes;
    try {
      runes = validateRunes(JSON.parse(dataElement.textContent).runes);
      if (!cryptoSource || typeof cryptoSource.getRandomValues !== 'function') throw new Error('No randomness source.');
    } catch (error) {
      announcement.textContent = 'The reading could not start in this browser. The complete rune reference is available below.';
      button.disabled = true;
      return;
    }

    widget.dataset.ready = 'true';
    button.disabled = false;
    function readingCount() {
      var selection = form.querySelector('input[name="rune-spread"]:checked');
      return selection && selection.value === 'three' ? 3 : 1;
    }
    form.addEventListener('change', function () {
      button.textContent = readingCount() === 1 ? 'Draw a rune' : 'Draw three runes';
    });
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      try {
        var count = readingCount();
        var drawn = drawRunes(runes, count, cryptoSource);
        renderReading(document, results, drawn);
        resultRegion.hidden = false;
        clear.disabled = false;
        summary.textContent = count === 1 ? 'A single rune to consider' : 'Past, present and a possible path';
        var positions = count === 1 ? ['Focus'] : ['Past', 'Present', 'Possible path'];
        announcement.textContent = 'Your reading is ready. ' + drawn.map(function (rune, index) {
          return positions[index] + ': ' + rune.name + ', ' + rune.keyword + '.';
        }).join(' ') + ' Read the interpretations below.';
      } catch (error) {
        announcement.textContent = 'Your browser could not create a random draw. Please try again, or explore the rune reference below.';
      }
    });
    clear.addEventListener('click', function () {
      results.replaceChildren();
      resultRegion.hidden = true;
      clear.disabled = true;
      announcement.textContent = 'Reading cleared. Choose a reading and draw when you are ready.';
      button.focus();
    });
  }

  return { randomIndex: randomIndex, drawRunes: drawRunes, validateRunes: validateRunes, mount: mount };
});

(function () {
  'use strict';
  if (typeof window === 'undefined') return;

  function revealRuneCitation() {
    var hash = window.location.hash;
    if (!hash) return;
    var id;
    try { id = decodeURIComponent(hash.slice(1)); } catch (_) { return; }
    var linked = window.document.getElementById(id);
    var panel = linked && linked.closest('.portable-runes details');
    if (panel) panel.open = true;
  }

  if (window.document.readyState === 'loading') {
    window.document.addEventListener('DOMContentLoaded', revealRuneCitation, { once: true });
  } else {
    revealRuneCitation();
  }
  window.addEventListener('hashchange', revealRuneCitation);
})();
