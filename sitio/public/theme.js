(function () {
  var t = null, d = document.documentElement;
  try { t = localStorage.getItem('tr-theme'); } catch (e) { /* sin almacenamiento */ }
  if (t !== 'dark' && t !== 'light') {
    t = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  d.setAttribute('data-theme', t);
  d.classList.add('js');
})();
