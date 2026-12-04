// Injeta dados e script no contexto da página (precisa de window.Campaign do Roll20)
(function () {
  function inject(path, cb) {
    const s = document.createElement('script');
    s.src = (typeof browser !== "undefined" ? browser : chrome).runtime.getURL(path);
    s.onload = () => { s.remove(); if (cb) cb(); };
    (document.head || document.documentElement).appendChild(s);
  }
  inject('data.js', () => inject('page.js'));
})();
