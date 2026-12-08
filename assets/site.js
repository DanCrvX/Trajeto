'use strict';

const menu = document.querySelector('.mobile-nav');
if (menu) {
  document.addEventListener('click', event => {
    if (!menu.contains(event.target) || event.target.closest('a')) menu.open = false;
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu.open) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });
}

const filters = Array.from(document.querySelectorAll('button[data-category]'));
if (filters.length) {
  const rows = Array.from(document.querySelectorAll('#entries [data-post-category]'));
  const status = document.querySelector('.filter-status');
  const empty = document.querySelector('#empty');
  function showCategory(category) {
    if (!filters.some(button => button.dataset.category === category)) category = 'all';
    let count = 0;
    for (const row of rows) {
      row.hidden = category !== 'all' && row.dataset.postCategory !== category;
      if (!row.hidden) count += 1;
    }
    for (const button of filters) {
      button.setAttribute('aria-pressed', String(button.dataset.category === category));
    }
    status.textContent = `${count} ${count === 1 ? status.dataset.singular : status.dataset.plural}`;
    empty.hidden = count !== 0;
  }
  function restoreCategory() {
    showCategory(new URLSearchParams(location.search).get('category') || 'all');
  }
  for (const button of filters) {
    button.addEventListener('click', () => {
      const category = button.dataset.category;
      const url = new URL(location.href);
      if (category === 'all') url.searchParams.delete('category');
      else url.searchParams.set('category', category);
      try { history.replaceState(null, '', url); } catch { /* Local files can restrict history updates. */ }
      showCategory(category);
    });
  }
  window.addEventListener('popstate', restoreCategory);
  restoreCategory();
}

for (const link of document.querySelectorAll('.languages a')) {
  link.addEventListener('click', () => {
    const dest = new URL(link.href);
    dest.hash = location.hash;
    if (filters.length) dest.search = location.search;
    link.href = dest.href;
  });
}
