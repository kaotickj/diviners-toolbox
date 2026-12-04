(function (root, factory) {
  'use strict';

  const reader = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = reader;
  } else if (root.document) {
    reader.mount(root.document, root.crypto);
  }
})(typeof globalThis === 'object' ? globalThis : this, function () {
  'use strict';

  const UINT32_RANGE = 0x100000000;
  const BEGINNER_EXCLUSIONS = new Set([6, 7, 10, 13, 15, 18]);

  function randomIndex(size, cryptoSource) {
    const ceiling = UINT32_RANGE - UINT32_RANGE % size;
    const sample = new Uint32Array(1);
    do {
      cryptoSource.getRandomValues(sample);
    } while (sample[0] >= ceiling);
    return sample[0] % size;
  }

  function validateDeck(deck) {
    if (!Array.isArray(deck) || deck.length !== 22) {
      throw new Error('The Major Arcana deck must have 22 cards.');
    }
    deck.forEach((card, index) => {
      const art = card.art;
      const image = String(index).padStart(2, '0') + '.webp';
      if (card.number !== index || !card.name || !card.upright || !card.reversed ||
          !card.reflection || art.file !== image || !Number.isInteger(art.width) ||
          !Number.isInteger(art.height) || art.width < 1 || art.height < 1) {
        throw new Error('A Major Arcana card is incomplete.');
      }
    });
    return deck;
  }

  function shufflePacket(deck, cryptoSource) {
    const packet = deck.map(card => ({ card, reversed: randomIndex(2, cryptoSource) === 1 }));
    for (let index = packet.length - 1; index > 0; index -= 1) {
      const swapIndex = randomIndex(index + 1, cryptoSource);
      [packet[index], packet[swapIndex]] = [packet[swapIndex], packet[index]];
    }
    if (packet.every(entry => entry.reversed === packet[0].reversed)) {
      const entry = packet[randomIndex(packet.length, cryptoSource)];
      entry.reversed = !entry.reversed;
    }
    return packet;
  }

  function cutPacket(packet, cryptoSource) {
    const first = 1 + randomIndex(packet.length - 1, cryptoSource);
    const compact = 1 + randomIndex(packet.length - 2, cryptoSource);
    const second = compact < first ? compact : compact + 1;
    const [top, bottom] = [first, second].sort((a, b) => a - b);

    // Put the first portion on the right. Gather right to left, adding each pile on top.
    return [...packet.slice(bottom), ...packet.slice(top, bottom), ...packet.slice(0, top)];
  }

  function drawContemplation(deck, includeAll, cryptoSource) {
    const pool = includeAll ? deck : deck.filter(card => !BEGINNER_EXCLUSIONS.has(card.number));
    return pool[randomIndex(pool.length, cryptoSource)];
  }

  function element(document, tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function cardImage(document, card, reversed = false) {
    const img = element(document, 'img', 'tarot-card-image');
    img.classList.toggle('tarot-card-reversed', reversed);
    const galleryArtwork = document.querySelector('[data-tarot-art="' + card.number + '"]');
    img.src = galleryArtwork ? galleryArtwork.getAttribute('src') : 'assets/tarot/' + card.art.file;
    img.width = card.art.width;
    img.height = card.art.height;
    img.alt = card.displayName + (reversed ? ', reversed' : '') + ', Rider–Waite–Smith Tarot';
    return img;
  }

  function revealPosition(document, slot, position, draw, notes) {
    const { card, reversed } = draw;
    const title = (reversed ? 'Reversed' : 'Upright') + ' · ' + card.name;

    slot.classList.add('is-revealed');
    slot.querySelector('.tarot-card-back').replaceWith(cardImage(document, card, reversed));
    slot.querySelector('.tarot-slot-caption').textContent = title;

    const note = element(document, 'li', 'tarot-reading-note');
    const label = element(document, 'p', 'tarot-position-label', position.number + ' · ' + position.label);
    const heading = element(document, 'h5', 'tarot-reading-card', card.name);
    const orientation = element(document, 'span', 'tarot-orientation', reversed ? 'Reversed' : 'Upright');
    const detail = element(document, 'p', 'tarot-position-note', position.detail);
    const meaning = element(document, 'p', 'tarot-reading-meaning', reversed ? card.reversed : card.upright);
    const reflection = element(document, 'p', 'tarot-reading-prompt', card.reflection);
    heading.append(' ', orientation);
    note.append(label, heading, detail, meaning, reflection);
    notes.appendChild(note);
    return position.number + ': ' + title;
  }

  function mountSpread(document, app, deck, spread, cryptoSource) {
    const setup = app.querySelector('[data-tarot-setup]');
    const shuffle = setup.querySelector('button');
    const question = setup.querySelector('textarea');
    const session = app.querySelector('[data-tarot-session]');
    const stage = app.querySelector('[data-tarot-stage]');
    const action = app.querySelector('[data-tarot-action]');
    const reset = app.querySelector('[data-tarot-reset]');
    const questionLine = app.querySelector('[data-tarot-question-line]');
    const status = app.querySelector('[data-tarot-status]');
    const workspace = app.querySelector('[data-tarot-workspace]');
    const notes = app.querySelector('[data-tarot-notes]');
    const slots = Array.from(app.querySelectorAll('[data-tarot-slot]'));
    const unopened = slots.map(slot => slot.cloneNode(true));
    let reading;

    function updateSession(message, nextAction, announcement = message) {
      stage.textContent = message;
      action.hidden = !nextAction;
      if (nextAction) action.textContent = nextAction;
      status.textContent = announcement;
    }

    setup.addEventListener('submit', event => {
      event.preventDefault();
      reading = { packet: shufflePacket(deck, cryptoSource), cards: [], nextGroup: 0 };
      const prompt = question.value.trim();
      questionLine.textContent = prompt;
      questionLine.hidden = !prompt;
      setup.hidden = true;
      session.hidden = false;
      updateSession('The 22 Major Arcana are mixed, with some cards turned end for end.', 'Cut, collect and deal');
      action.focus();
    });

    action.addEventListener('click', () => {
      if (!reading.cards.length) {
        reading.cards = cutPacket(reading.packet, cryptoSource).slice(0, spread.positions.length);
        workspace.hidden = false;
        updateSession('Seven cards are dealt face down in the Split Hexagram.', 'Reveal cards 1 and 2');
        return;
      }

      const group = spread.revealGroups[reading.nextGroup];
      const revealed = group.map(number => revealPosition(
        document, slots[number - 1], spread.positions[number - 1], reading.cards[number - 1], notes
      ));
      reading.nextGroup += 1;
      const next = spread.revealGroups[reading.nextGroup];
      const message = next
        ? 'Read the revealed ' + (group.length === 2 ? 'pair together' : 'card in its position') + ' before turning the next card.'
        : 'All seven cards are face up. Read the outcome alongside the advice and what you want.';
      updateSession(message, next ? 'Reveal card ' + next[0] : '', revealed.join('. ') + '. ' + message);
      if (!next) stage.focus({ preventScroll: true });
    });

    reset.addEventListener('click', () => {
      slots.forEach((slot, index) => {
        const replacement = unopened[index].cloneNode(true);
        slot.replaceWith(replacement);
        slots[index] = replacement;
      });
      reading = undefined;
      notes.replaceChildren();
      workspace.hidden = true;
      session.hidden = true;
      status.textContent = 'Reading cleared.';
      setup.hidden = false;
      setup.reset();
      question.focus();
    });

    shuffle.disabled = false;
  }

  function mountContemplation(document, app, deck, cryptoSource) {
    const form = app.querySelector('[data-contemplation-form]');
    const button = form.querySelector('button');
    const result = app.querySelector('[data-contemplation-result]');
    const status = app.querySelector('[data-contemplation-status]');

    form.addEventListener('submit', event => {
      event.preventDefault();
      const includeAll = form.elements.namedItem('contemplation-pool').value === 'all';
      const card = drawContemplation(deck, includeAll, cryptoSource);
      const figure = element(document, 'figure', 'tarot-contemplation-card');
      const notes = element(document, 'div', 'tarot-contemplation-note');
      const heading = element(document, 'h5', '', card.number + ' · ' + card.name);
      const guidance = element(document, 'p', '', 'Look at the image for up to three minutes. Set the card down, take three deep breaths, and note the card number and name, what you noticed, and what came to mind.');
      figure.append(cardImage(document, card));
      notes.append(heading, guidance);
      result.replaceChildren(figure, notes);
      result.hidden = false;
      status.textContent = 'Contemplation card: ' + card.name + '.';
      button.textContent = 'Draw another contemplation card';
    });
    button.disabled = false;
  }

  function mount(document, cryptoSource) {
    const app = document.querySelector('[data-tarot-reader]');
    const data = document.getElementById('tarot-data');
    if (!app || !data || app.dataset.ready === 'true') return;
    try {
      const { cards, spread } = JSON.parse(data.textContent);
      const deck = validateDeck(cards);
      if (!cryptoSource || typeof cryptoSource.getRandomValues !== 'function') {
        throw new Error('Secure randomness is unavailable.');
      }
      mountSpread(document, app, deck, spread, cryptoSource);
      mountContemplation(document, app, deck, cryptoSource);
      app.dataset.ready = 'true';
    } catch (error) {
      app.querySelector('[data-tarot-status]').textContent =
        'The reader could not start in this browser. The complete Major Arcana gallery is available below.';
    }
  }

  return { cutPacket, drawContemplation, mount, shufflePacket, validateDeck };
});
