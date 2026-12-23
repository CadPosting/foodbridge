document.documentElement.classList.add('js');
const menu = document.querySelector('.menu');
const nav = document.querySelector('nav');
menu.addEventListener('click', () => {
  menu.setAttribute('aria-expanded', String(nav.classList.toggle('open')));
});
nav.addEventListener('click', () => {
  nav.classList.remove('open');
  menu.setAttribute('aria-expanded', 'false');
});

const search = document.querySelector('#search');
search?.addEventListener('input', () => {
  const term = search.value.toLowerCase().trim();
  const cards = [...document.querySelectorAll('.food')];
  for (const card of cards) {
    card.hidden = !card.textContent.toLowerCase().includes(term);
  }
  document.querySelector('#empty').hidden = cards.some(card => !card.hidden);
});

for (const table of document.querySelectorAll('table')) {
  const headers = [...table.querySelectorAll('th')];
  for (const row of table.rows) {
    for (const cell of row.cells) {
      cell.dataset.title = headers[cell.cellIndex]?.textContent || '';
    }
  }
}
for (const button of document.querySelectorAll('.danger')) {
  button.form.addEventListener('submit', event => {
    if (!confirm(button.textContent.trim() + ' this ' +
        (button.textContent.trim() === 'Reject' ? 'account' :
         button.textContent.trim() === 'Cancel' ? 'reservation' : 'listing') + '?')) {
      event.preventDefault();
    }
  });
}
