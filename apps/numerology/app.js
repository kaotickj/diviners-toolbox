'use strict';

(() => {
  const calculator = document.getElementById('name-calculator');
  if (!calculator) return;

  const input = document.getElementById('person-name');
  const result = document.getElementById('number-result');

  calculator.addEventListener('submit', (event) => {
    event.preventDefault();
    const letters = input.value.normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toUpperCase()
      .match(/[A-Z]/g) || [];

    if (!letters.length) {
      result.textContent = 'Enter at least one letter A–Z.';
      return;
    }

    const total = letters.reduce((sum, letter) => sum + ((letter.charCodeAt(0) - 65) % 9) + 1, 0);
    let reduced = total;
    while (reduced > 9) {
      reduced = String(reduced).split('').reduce((sum, digit) => sum + Number(digit), 0);
    }
    result.textContent = `Letter sum: ${total}. Reduced number: ${reduced}.`;
  });
})();
