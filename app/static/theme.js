(function () {
  var KEY = 'lootdrop-theme';
  function apply(t) {
    document.documentElement.setAttribute('data-theme', t);
    document.querySelectorAll('[data-theme-set]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-theme-set') === t ? 'true' : 'false');
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-theme-set]');
    if (!b) return;
    var t = b.getAttribute('data-theme-set');
    apply(t);
    try { localStorage.setItem(KEY, t); } catch (err) {}
  });
  apply(document.documentElement.getAttribute('data-theme') || 'dark');
})();
