/* Lootdrop index page: filters, game modal and claimed state.
   Loaded as a classic script (inline onclick handlers in index.html call these globals). */

// Server-provided data lives in data-* attributes of #index-config (see index.html).
const INDEX_CONFIG = document.getElementById('index-config').dataset;

const systemGroups = JSON.parse(INDEX_CONFIG.systemGroups || '{}');
const storeGroups  = JSON.parse(INDEX_CONFIG.storeGroups  || '{}');

const TEXT_FREE     = INDEX_CONFIG.textFree;
const TEXT_CLAIMED  = INDEX_CONFIG.textClaimed;
const TEXT_MARK     = INDEX_CONFIG.textMark;
const TEXT_UNMARK   = INDEX_CONFIG.textUnmark;
const TEXT_ALL      = INDEX_CONFIG.textAll;
const TEXT_SELECTED = INDEX_CONFIG.textSelected;
const TEXT_SYSTEM   = INDEX_CONFIG.textSystem;
const TEXT_STORE    = INDEX_CONFIG.textStore;

const CLAIMED_KEY  = 'free_games_claimed';
const FILTER_KEY   = 'free_games_filters';

// claimed IDs cached in memory; localStorage is source of truth on load
let claimedIds = (function() {
  try { return new Set(JSON.parse(localStorage.getItem(CLAIMED_KEY) || '[]')); }
  catch { return new Set(); }
})();

function saveClaimedIds() {
  localStorage.setItem(CLAIMED_KEY, JSON.stringify([...claimedIds]));
}

function markClaimed(gameId) {
  if (!gameId) return;
  claimedIds.add(String(gameId));
  saveClaimedIds();
  applyClaimedState();
  if (currentModalId == gameId) updateModalClaimedState();
}

function toggleClaim(gameId) {
  if (!gameId) return;
  const id = String(gameId);
  claimedIds.has(id) ? claimedIds.delete(id) : claimedIds.add(id);
  saveClaimedIds();
  applyClaimedState();
  if (currentModalId == gameId) updateModalClaimedState();
}

function applyClaimedState() {
  document.querySelectorAll('.game-card').forEach(card => {
    const cl = claimedIds.has(String(card.dataset.id));
    card.classList.toggle('is-claimed', cl);

    const badge = card.querySelector('.free-badge');
    if (badge) badge.textContent = cl ? TEXT_CLAIMED : TEXT_FREE;

    const btn = card.querySelector('.claim-toggle-btn');
    if (btn) btn.textContent = cl ? TEXT_UNMARK : TEXT_MARK;
  });
}

// filters

const _savedFilters = (function() {
  try {
    const s = JSON.parse(localStorage.getItem(FILTER_KEY) || '{}');
    return { systems: new Set(s.systems || []), stores: new Set(s.stores || []) };
  } catch { return { systems: new Set(), stores: new Set() }; }
})();

let activeSystems = _savedFilters.systems;
let activeStores  = _savedFilters.stores;

function saveFilters() {
  localStorage.setItem(FILTER_KEY, JSON.stringify({
    systems: [...activeSystems],
    stores:  [...activeStores],
  }));
}

function onFilterChange(name, cb) {
  const activeSet = name === 'system' ? activeSystems : activeStores;
  const allCb = document.querySelector(`.${name}-cb[value="__all__"]`);
  const itemCbs = [...document.querySelectorAll(`.${name}-cb:not([value="__all__"])`)];

  if (cb.value === '__all__') {
    activeSet.clear();
    itemCbs.forEach(c => c.checked = false);
    allCb.checked = true;
  } else {
    cb.checked ? activeSet.add(cb.value) : activeSet.delete(cb.value);
    allCb.checked = activeSet.size === 0;
    itemCbs.forEach(c => { if (c.value === cb.value) c.checked = activeSet.has(c.value); });
  }

  const prefix = name === 'system' ? TEXT_SYSTEM : TEXT_STORE;
  updateLabel(name, activeSet, prefix);
  saveFilters();
  applyFilters();
}

function toggleDropdown(name) {
  const panel   = document.getElementById(`dd-${name}-panel`);
  const chevron = document.getElementById(`dd-${name}-chevron`);
  const isOpen  = !panel.classList.contains('hidden');
  closeAllDropdowns();
  if (!isOpen) {
    panel.classList.remove('hidden');
    chevron.classList.add('rotate-180');
  }
}

function closeAllDropdowns() {
  ['system', 'store'].forEach(name => {
    document.getElementById(`dd-${name}-panel`).classList.add('hidden');
    document.getElementById(`dd-${name}-chevron`).classList.remove('rotate-180');
  });
}

document.addEventListener('click', e => {
  if (!e.target.closest('[id^="dd-"]')) closeAllDropdowns();
});

function updateLabel(name, activeSet, prefix) {
  const label = document.getElementById(`dd-${name}-label`);
  if (activeSet.size === 0)      label.textContent = `${prefix}: ${TEXT_ALL}`;
  else if (activeSet.size === 1) label.textContent = `${prefix}: ${[...activeSet][0]}`;
  else                           label.textContent = `${prefix}: ${activeSet.size} ${TEXT_SELECTED}`;
}

function applyFilters() {
  const cards = document.querySelectorAll('.game-card');
  let visible = 0;
  cards.forEach(card => {
    const platforms = card.dataset.platforms
      ? card.dataset.platforms.split(', ').map(p => p.trim())
      : [];
    const systemOk = activeSystems.size === 0
      || [...activeSystems].some(g => (systemGroups[g] || []).some(p => platforms.includes(p)));
    const storeOk = activeStores.size === 0
      || [...activeStores].some(g => (storeGroups[g] || []).some(p => platforms.includes(p)));
    const show = systemOk && storeOk;
    card.classList.toggle('hidden', !show);
    if (show) visible++;
  });
  const noResults = document.getElementById('no-results');
  if (noResults) noResults.classList.toggle('hidden', visible > 0);
}

// modal

let currentModalId = null;

function getGameData(id) {
  const c = document.querySelector(`#all-game-data [data-id="${id}"]`);
  if (!c) return null;
  const text = sel => c.querySelector(sel)?.textContent.trim() || '';
  return {
    title:        text('.gd-title'),
    image:        text('.gd-image'),
    worth:        text('.gd-worth'),
    platforms:    text('.gd-platforms'),
    endDate:      text('.gd-end-date'),
    url:          text('.gd-url'),
    description:  text('.gd-description'),
    instructions: text('.gd-instructions'),
  };
}

function updateModalClaimedState() {
  const claimed = claimedIds.has(String(currentModalId));
  const badge = document.getElementById('modal-free-badge');
  badge.textContent = claimed ? TEXT_CLAIMED : TEXT_FREE;
  badge.classList.toggle('is-claimed', claimed);

  const btn = document.getElementById('modal-claim-btn');
  btn.textContent = claimed ? TEXT_UNMARK : TEXT_MARK;
}

function openModal(card) {
  const id = card.dataset.id;
  const g = getGameData(id);
  if (!g) return;
  currentModalId = id;

  const imgWrap = document.getElementById('modal-image-wrap');
  const img = document.getElementById('modal-image');
  if (g.image) { img.src = g.image; img.alt = g.title; imgWrap.classList.remove('hidden'); }
  else          { imgWrap.classList.add('hidden'); }

  const worthEl = document.getElementById('modal-worth');
  if (g.worth && !['N/A', '$0.00', ''].includes(g.worth)) {
    worthEl.textContent = g.worth; worthEl.classList.remove('hidden');
  } else { worthEl.classList.add('hidden'); }

  document.getElementById('game-modal-title').textContent = g.title;

  const platEl = document.getElementById('modal-platforms');
  platEl.innerHTML = '';
  g.platforms.split(', ').filter(Boolean).forEach(p => {
    const span = document.createElement('span');
    span.className = 'chip';
    span.textContent = p.trim();
    platEl.appendChild(span);
  });

  document.getElementById('modal-end-date').textContent = g.endDate;
  document.getElementById('modal-description').textContent = g.description;
  document.getElementById('modal-description-wrap').classList.toggle('hidden', !g.description);
  document.getElementById('modal-instructions').textContent = g.instructions;
  document.getElementById('modal-instructions-wrap').classList.toggle('hidden', !g.instructions);

  const claimLink = document.getElementById('modal-claim-link');
  if (g.url) { claimLink.href = g.url; claimLink.classList.remove('hidden'); }
  else        { claimLink.classList.add('hidden'); }

  updateModalClaimedState();
  document.getElementById('game-modal').classList.remove('hidden');
  document.body.style.overflow = 'hidden';
}

function closeGameModal() {
  document.getElementById('game-modal').classList.add('hidden');
  document.body.style.overflow = '';
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeGameModal();
});

// restore UI on load
function restoreFilterUI() {
  ['system', 'store'].forEach(name => {
    const activeSet = name === 'system' ? activeSystems : activeStores;
    if (activeSet.size === 0) return;
    document.querySelector(`.${name}-cb[value="__all__"]`).checked = false;
    document.querySelectorAll(`.${name}-cb:not([value="__all__"])`).forEach(cb => {
      cb.checked = activeSet.has(cb.value);
    });
    updateLabel(name, activeSet, name === 'system' ? TEXT_SYSTEM : TEXT_STORE);
  });
}

restoreFilterUI();
applyFilters();
applyClaimedState();
