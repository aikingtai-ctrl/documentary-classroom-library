/* Documentary Classroom: sourced artwork and an honest, title-specific archival cover. */
(function () {
  'use strict';

  var BASE = window.__JT_BASE__ || new URL('.', location.href).pathname;
  var pageFilms = window.__JT_DOC_PAGE_FILMS__ || [];
  var detailFilm = window.__JT_DOC_DETAIL_FILM__ || null;
  var catalog = Object.create(null);
  var scheduled = false;

  function safeImageUrl(value) {
    if (typeof value !== 'string') return '';
    try {
      var url = new URL(value, location.href);
      return url.protocol === 'https:' ? url.href : '';
    } catch (_) { return ''; }
  }

  function hashId(id) {
    var hash = 2166136261;
    for (var i = 0; i < id.length; i++) {
      hash ^= id.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return hash >>> 0;
  }

  function imageLabel(record) {
    if (record.displayLabel) return record.displayLabel;
    if (record.kind === 'concept_poster') return '原创概念海报';
    if (record.kind === 'film_frame') return '真实影片画面';
    if (record.kind === 'poster') return '海报';
    if (record.kind === 'wikidata_commons_image') return '条目图像';
    if (record.kind === 'imdb_title_image') return '作品图像';
    return '档案影像';
  }

  function addArchiveCover(cover, film, record) {
    var id = String(film.id || '');
    if (cover.dataset.jtFilmId === id && cover.dataset.jtArtwork === (record && record.url || '') && cover.querySelector('.jt-poster-title')) return;
    cover.dataset.jtFilmId = id;
    cover.dataset.jtArtwork = record && record.url || '';
    cover.querySelectorAll('.jt-poster-image,.jt-poster-title,.jt-poster-kind').forEach(function (el) { el.remove(); });
    cover.classList.remove('jt-has-image');
    cover.style.setProperty('--jt-hue', String(145 + hashId(id) % 115));

    var title = document.createElement('span');
    title.className = 'jt-poster-title';
    title.textContent = film.originalTitle || film.title || '片名待核';
    cover.appendChild(title);

    var kind = document.createElement('span');
    kind.className = 'jt-poster-kind';
    kind.textContent = '档案封面 · 原版海报待收录';
    cover.appendChild(kind);

    var imageUrl = record && safeImageUrl(record.url);
    if (!imageUrl) return;
    var image = document.createElement('img');
    image.className = 'jt-poster-image';
    image.alt = (film.title || film.originalTitle || '作品') + '的' + imageLabel(record);
    image.loading = 'lazy';
    image.decoding = 'async';
    image.referrerPolicy = 'no-referrer';
    image.addEventListener('load', function () {
      if (image.naturalWidth < 80 || image.naturalHeight < 80) {
        image.remove();
        kind.textContent = '档案封面 · 图片分辨率不足';
        return;
      }
      cover.classList.add('jt-has-image');
      kind.textContent = imageLabel(record);
      var credit = record.provenance || {};
      if (credit.author && credit.license) {
        kind.textContent += ' · ' + credit.author + ' · ' + credit.license;
      }
    });
    image.addEventListener('error', function () {
      image.remove();
      cover.classList.remove('jt-has-image');
      kind.textContent = '档案封面 · 图片暂不可用';
    });
    image.src = imageUrl;
    cover.insertBefore(image, cover.firstChild);
  }

  function decorateCards() {
    var cards = document.querySelectorAll('.film-grid .film-card');
    if (!cards.length || cards.length !== pageFilms.length) return;
    cards.forEach(function (card, index) {
      var film = pageFilms[index];
      var cover = card.querySelector('.film-cover');
      if (film && cover) addArchiveCover(cover, film, catalog[String(film.id)]);
    });
  }

  function decorateDetail() {
    if (!detailFilm) return;
    var dialog = document.querySelector('dialog.film-dialog[open]');
    if (!dialog) return;
    var header = dialog.querySelector('.dialog-header');
    if (!header) return;
    var record = catalog[String(detailFilm.id)];
    var url = record && safeImageUrl(record.url);
    if (header.dataset.jtFilmId === String(detailFilm.id) && header.dataset.jtArtwork === (url || '') && header.querySelector('.jt-detail-artwork')) return;
    var old = header.querySelector('.jt-detail-artwork');
    if (old) old.remove();
    header.dataset.jtFilmId = String(detailFilm.id);
    header.dataset.jtArtwork = url || '';
    var figure = document.createElement('figure');
    figure.className = 'jt-detail-artwork';
    var caption = document.createElement('figcaption');
    if (url) {
      var image = document.createElement('img');
      image.alt = (detailFilm.title || '作品') + '的' + imageLabel(record);
      image.loading = 'lazy';
      image.referrerPolicy = 'no-referrer';
      image.addEventListener('error', function () {
        image.remove();
        figure.classList.add('jt-detail-fallback');
        caption.textContent = '原版海报待收录';
      });
      image.src = url;
      figure.appendChild(image);
      var source = safeImageUrl(record.sourceUrl);
      if (source) {
        var link = document.createElement('a');
        link.href = source;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.textContent = '图像来源：' + (record.provider || record.provenance && record.provenance.provider || '作品档案') + ' ↗';
        caption.appendChild(link);
      } else {
        caption.textContent = '图像来源：' + (record.provider || record.provenance && record.provenance.provider || '作品档案');
      }
      var credit = record.provenance || {};
      if (credit.author || credit.license) {
        caption.appendChild(document.createElement('br'));
        if (credit.author) caption.appendChild(document.createTextNode('作者：' + credit.author));
        if (credit.author && credit.license) caption.appendChild(document.createTextNode(' · '));
        if (credit.license) {
          var licenseUrl = safeImageUrl(credit.licenseUrl);
          if (licenseUrl) {
            var licenseLink = document.createElement('a');
            licenseLink.href = licenseUrl;
            licenseLink.target = '_blank';
            licenseLink.rel = 'noopener noreferrer';
            licenseLink.textContent = '许可：' + credit.license + ' ↗';
            caption.appendChild(licenseLink);
          } else {
            caption.appendChild(document.createTextNode('许可：' + credit.license));
          }
        }
      }
    } else {
      figure.classList.add('jt-detail-fallback');
      caption.textContent = '原版海报待收录';
    }
    var fallback = document.createElement('span');
    fallback.className = 'jt-detail-cover-title';
    fallback.textContent = detailFilm.originalTitle || detailFilm.title || '片名待核';
    figure.appendChild(fallback);
    figure.appendChild(caption);
    header.insertBefore(figure, header.firstChild);
  }

  function decorate() {
    scheduled = false;
    decorateCards();
    decorateDetail();
  }

  function schedule() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(decorate);
  }

  window.__JT_DOC_POSTERS__ = {
    onList: function (films) { pageFilms = Array.isArray(films) ? films : []; schedule(); },
    onDetail: function (film) { detailFilm = film || null; schedule(); }
  };
  // The source site has no mirror shim; capture its own catalogue responses.
  if (!document.getElementById('jintai-doc-shim') && typeof window.fetch === 'function') {
    var siteFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
      var response = siteFetch(input, init);
      try {
        var raw = typeof input === 'string' ? input : input && input.url;
        var url = new URL(raw, location.href);
        var method = ((init && init.method) || (input && input.method) || 'GET').toUpperCase();
        if (url.origin === location.origin && url.pathname.indexOf('/api/library') !== -1 && method === 'GET' && !url.searchParams.has('export')) {
          response.then(function (result) {
            if (!result.ok) return;
            result.clone().json().then(function (data) {
              if (Array.isArray(data.films)) window.__JT_DOC_POSTERS__.onList(data.films);
              if (data.film && data.film.id) window.__JT_DOC_POSTERS__.onDetail(data.film);
            }).catch(function () {});
          }).catch(function () {});
        }
      } catch (_) {}
      return response;
    };
    var findInitialList = function () {
      setTimeout(function () {
        if (!pageFilms.length && document.querySelector('.film-grid .film-card')) {
          window.fetch(new URL('api/library', location.origin).href).catch(function () {});
        }
      }, 1000);
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', findInitialList, { once: true });
    else findInitialList();
  }
  new MutationObserver(schedule).observe(document.documentElement, { childList: true, subtree: true });
  fetch(BASE + 'data/poster_catalog.json?v=20261208allr16', { cache: 'no-cache' })
    .then(function (response) { if (!response.ok) throw Error('poster catalog unavailable'); return response.json(); })
    .then(function (data) { catalog = data.posters || data; schedule(); })
    .catch(function () { schedule(); });
  schedule();
})();
