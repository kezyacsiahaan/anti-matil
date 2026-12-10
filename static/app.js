/* ANTI MATIL: interaksi kecil (vanilla JavaScript, tanpa library).
 * Semua form tetap berfungsi tanpa JavaScript; script ini hanya menambah kenyamanan:
 * modal, tampilkan password, salin kode, notifikasi, menu mobile,
 * konfirmasi hapus, auto-submit status, dan bantuan kalender.
 */
(function () {
  'use strict';

  function $(selector, root) { return (root || document).querySelector(selector); }
  function $$(selector, root) { return Array.prototype.slice.call((root || document).querySelectorAll(selector)); }

  // ---- Modal (<dialog>) -------------------------------------------------
  function openModal(id) {
    var dialog = document.getElementById(id);
    if (!dialog || typeof dialog.showModal !== 'function') return null;
    dialog.showModal();
    var first = dialog.querySelector('input:not([type=hidden]), select, textarea');
    if (first) first.focus();
    return dialog;
  }

  document.addEventListener('click', function (event) {
    var opener = event.target.closest('[data-open]');
    if (opener) {
      event.preventDefault();
      event.stopPropagation();
      openModal(opener.getAttribute('data-open'));
      return;
    }
    var closer = event.target.closest('[data-close]');
    if (closer) {
      var dialog = closer.closest('dialog');
      if (dialog) dialog.close();
      return;
    }
    // Klik di luar kotak modal (di backdrop) menutup modal.
    if (event.target.tagName === 'DIALOG') event.target.close();
  });

  $$('dialog[data-autoopen]').forEach(function (dialog) { openModal(dialog.id); });

  // ---- Tampilkan / sembunyikan password -----------------------------------
  $$('[data-toggle-password]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var input = btn.parentElement.querySelector('input');
      var show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-label', show ? 'Sembunyikan password' : 'Tampilkan password');
      btn.classList.toggle('is-on', show);
    });
  });

  // ---- Salin kode undangan --------------------------------------------------
  $$('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var source = btn.parentElement.querySelector('[data-copy-source]');
      if (!source || !navigator.clipboard) return;
      navigator.clipboard.writeText(source.textContent.trim()).then(function () {
        var label = btn.querySelector('span');
        var old = label.textContent;
        label.textContent = 'Tersalin!';
        setTimeout(function () { label.textContent = old; }, 1600);
      });
    });
  });

  // ---- Notifikasi (toast) hilang otomatis -------------------------------------
  var toast = $('[data-toast]');
  if (toast) {
    var hide = function () {
      toast.classList.add('is-hiding');
      setTimeout(function () { toast.remove(); }, 200);
    };
    var timer = setTimeout(hide, 4500);
    toast.querySelector('[data-toast-close]').addEventListener('click', function () { clearTimeout(timer); hide(); });
    // Hapus ?msg=... dari URL agar notifikasi tidak muncul lagi saat reload.
    if (window.history.replaceState && location.search.indexOf('msg=') !== -1) {
      var params = new URLSearchParams(location.search);
      params.delete('msg');
      var query = params.toString();
      history.replaceState(null, '', location.pathname + (query ? '?' + query : '') + location.hash);
    }
  }

  // ---- Menu navigasi di layar kecil ---------------------------------------------
  $$('[data-nav-open]').forEach(function (btn) {
    btn.addEventListener('click', function () { document.body.classList.add('nav-open'); });
  });
  $$('[data-nav-close]').forEach(function (el) {
    el.addEventListener('click', function () { document.body.classList.remove('nav-open'); });
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') document.body.classList.remove('nav-open');
  });

  // ---- Konfirmasi sebelum tindakan penting ----------------------------------------
  document.addEventListener('submit', function (event) {
    var trigger = event.submitter && event.submitter.getAttribute('data-confirm');
    if (trigger && !window.confirm(trigger)) event.preventDefault();
  });

  // ---- Kirim form otomatis saat pilihan berubah (status tugas, durasi rapat) -----
  $$('[data-autosubmit]').forEach(function (input) {
    input.addEventListener('change', function () { input.form.requestSubmit ? input.form.requestSubmit() : input.form.submit(); });
  });

  // ---- Ctrl/Cmd + Enter untuk mengirim pesan diskusi ------------------------------
  $$('[data-submit-shortcut]').forEach(function (area) {
    area.addEventListener('keydown', function (event) {
      if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        area.form.requestSubmit();
      }
    });
  });
  $$('[data-scroll-bottom]').forEach(function (list) { list.scrollTop = list.scrollHeight; });

  // ---- Kalender: klik area kosong untuk menambah jadwal -------------------------
  var cal = $('.cal');
  var addModal = document.getElementById('modal-event-new');
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function toClock(m) { return pad(Math.floor(m / 60)) + ':' + pad(m % 60); }
  function toMinutes(value) { var p = (value || '').split(':'); return p.length === 2 ? (+p[0]) * 60 + (+p[1]) : NaN; }

  if (cal && addModal) {
    var gridStart = parseInt(cal.getAttribute('data-grid-start'), 10);
    $$('.cal-day', cal).forEach(function (column) {
      column.addEventListener('click', function (event) {
        if (event.target !== column) return; // klik pada event ditangani modal edit
        var rect = column.getBoundingClientRect();
        var hourHeight = rect.height / parseInt(getComputedStyle(cal).getPropertyValue('--rows'), 10);
        var start = gridStart + Math.floor((event.clientY - rect.top) / hourHeight * 2) * 30;
        start = Math.min(start, 23 * 60);
        addModal.querySelector('[name=day]').value = column.getAttribute('data-day');
        addModal.querySelector('[name=start]').value = toClock(start);
        addModal.querySelector('[name=end]').value = toClock(Math.min(start + 60, 23 * 60 + 59));
        openModal('modal-event-new');
        checkConflict(addModal.querySelector('form'));
      });
    });
  }

  // ---- Kalender: peringatan bentrok sebelum menyimpan ------------------------------
  // Server tetap memeriksa ulang; ini hanya bantuan agar pengguna tahu lebih awal.
  var dataEl = document.getElementById('calendar-data');
  var calendarEvents = dataEl ? JSON.parse(dataEl.textContent) : [];

  function checkConflict(form) {
    var hint = form.querySelector('[data-conflict-hint]');
    if (!hint) return;
    var idInput = form.querySelector('[name=id]');
    var id = idInput ? parseInt(idInput.value, 10) : 0;
    var day = parseInt(form.querySelector('[name=day]').value, 10);
    var start = toMinutes(form.querySelector('[name=start]').value);
    var end = toMinutes(form.querySelector('[name=end]').value);
    var message = '';
    if (!isNaN(start) && !isNaN(end) && end <= start) {
      message = 'Jam selesai harus setelah jam mulai.';
    } else {
      var clash = calendarEvents.filter(function (ev) {
        return ev.id !== id && ev.day === day && ev.start < end && ev.end > start;
      })[0];
      if (clash) message = 'Bentrok dengan "' + clash.title + '" (' + toClock(clash.start) + '–' + toClock(clash.end) + ').';
    }
    hint.textContent = message;
    hint.hidden = !message;
  }

  $$('form').forEach(function (form) {
    if (!form.querySelector('[data-conflict-hint]')) return;
    checkConflict(form); // periksa juga nilai awal saat modal dibuka
    form.addEventListener('input', function () { checkConflict(form); });
    form.addEventListener('change', function () { checkConflict(form); });
  });

  // ---- Cungpruy: pesan kontekstual dari halaman -----------------------------------
  // Dijalankan sebelum static/mascot.js (urutan script defer), jadi mascot.js langsung
  // membaca tips yang sudah diperbarui. Isi pesan hanya dari data di halaman ini.
  var catWidget = document.getElementById('cat-mascot');
  var catBubble = document.getElementById('cat-bubble');
  var catMsg = document.getElementById('cat-msg');
  var CAT_EXPRS = ['expr-happy', 'expr-star', 'expr-shy'];
  var CLOSED_KEY = 'antimatil_cat_closed';

  function storage(fn) { try { return fn(window.sessionStorage); } catch (_) { return null; } }

  if (catWidget) {
    var pageLines = [];
    var pageMood = 'ok';
    var pageExpr = '';
    $$('[data-cat-say]').forEach(function (el) {
      try { pageLines = pageLines.concat(JSON.parse(el.getAttribute('data-cat-say'))); } catch (_) { /* abaikan */ }
      if (el.getAttribute('data-cat-mood') === 'warn') pageMood = 'warn';
      pageExpr = el.getAttribute('data-cat-expr') || pageExpr;
    });
    var toastText = toast ? (toast.querySelector('span') || {}).textContent : '';
    if (toastText) { pageLines.unshift('Meow~ ' + toastText); pageExpr = 'happy'; }

    if (pageLines.length) {
      var baseTips = [];
      try { baseTips = JSON.parse(catWidget.getAttribute('data-tips') || '[]'); } catch (_) { baseTips = []; }
      catWidget.setAttribute('data-tips', JSON.stringify(pageLines.concat(baseTips)));
      if (catMsg) catMsg.textContent = pageLines[0];
    }
    catWidget.classList.toggle('mood-warn', pageMood === 'warn');
    catWidget.classList.toggle('mood-ok', pageMood !== 'warn');
    if (pageExpr && CAT_EXPRS.indexOf('expr-' + pageExpr) !== -1) {
      catWidget.classList.add('expr-' + pageExpr);
      var initialExprTimer = setTimeout(function () { catWidget.classList.remove('expr-' + pageExpr); }, 2400);
      // Jika pengguna sudah berinteraksi, biarkan mascot.js yang mengatur ekspresi.
      catWidget.addEventListener('click', function () { clearTimeout(initialExprTimer); }, true);
    }

    // Di layar kecil balon mulai tertutup; jika pernah ditutup, tetap tertutup selama sesi
    // (kecuali ada peringatan baru dari halaman ini).
    var smallScreen = window.matchMedia && window.matchMedia('(max-width: 640px)').matches;
    var closedBefore = storage(function (s) { return s.getItem(CLOSED_KEY) === '1'; });
    if (catBubble && (smallScreen || (closedBefore && pageMood !== 'warn'))) catBubble.classList.add('is-hidden');

    // Balon tidak boleh menutupi tombol/form: jika bertabrakan dengan kontrol yang terlihat,
    // balon dilipat otomatis (kucingnya tetap ada, klik untuk membuka lagi).
    var CONTROLS = 'a, button, input, select, textarea, summary, label.pill, label.rate';
    var bubbleBlocks = function () {
      if (!catBubble || catBubble.classList.contains('is-hidden')) return false;
      var b = catBubble.getBoundingClientRect();
      return $$(CONTROLS).some(function (el) {
        if (el.closest('#cat-mascot') || el.closest('dialog') || el.closest('.sidebar')) return false;
        var r = el.getBoundingClientRect();
        return r.width && r.height && r.left < b.right && r.right > b.left && r.top < b.bottom && r.bottom > b.top;
      });
    };
    var foldIfBlocking = function () { if (bubbleBlocks()) catBubble.classList.add('is-hidden'); };
    var foldTimer = null;
    var scheduleFold = function () { clearTimeout(foldTimer); foldTimer = setTimeout(foldIfBlocking, 120); };
    window.addEventListener('scroll', scheduleFold, { passive: true });
    window.addEventListener('resize', scheduleFold);
    window.addEventListener('load', foldIfBlocking);

    var closeBtn = document.getElementById('cat-close-btn');
    if (closeBtn) closeBtn.addEventListener('click', function () { storage(function (s) { s.setItem(CLOSED_KEY, '1'); }); });
    ['cat-avatar-btn', 'cat-tip-btn'].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener('click', function () { storage(function (s) { s.removeItem(CLOSED_KEY); }); });
    });
  }

  // ---- Cungpruy mini: mata mengikuti kursor & ganti ekspresi saat diklik -------------
  var minis = $$('[data-cat-mini]');
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (minis.length && !reduceMotion) {
    var pending = null;
    var queued = false;
    document.addEventListener('mousemove', function (event) {
      pending = event;
      if (queued) return;
      queued = true;
      window.requestAnimationFrame(function () {
        queued = false;
        var ev = pending;
        minis.forEach(function (cat) {
          var rect = cat.getBoundingClientRect();
          if (rect.bottom < 0 || rect.top > window.innerHeight) return;
          var cx = rect.left + rect.width / 2;
          var cy = rect.top + rect.height / 2;
          var angle = Math.atan2(ev.clientY - cy, ev.clientX - cx);
          var dist = Math.min(2.6, Math.hypot(ev.clientX - cx, ev.clientY - cy) / 90);
          var transform = 'translate(' + (Math.cos(angle) * dist).toFixed(2) + 'px, ' + (Math.sin(angle) * dist).toFixed(2) + 'px)';
          $$('.cat-pupil', cat).forEach(function (pupil) { pupil.style.transform = transform; });
        });
      });
    });
  }
  var MINI_REACTIONS = [['expr-happy', '♥'], ['expr-star', '★'], ['expr-shy', '♪']];
  minis.forEach(function (cat) {
    var step = 0;
    var timer = null;
    var base = cat.getAttribute('data-base-expr');
    cat.addEventListener('click', function () {
      var reaction = MINI_REACTIONS[step % MINI_REACTIONS.length];
      step += 1;
      CAT_EXPRS.forEach(function (c) { cat.classList.remove(c); });
      cat.classList.add(reaction[0]);
      cat.classList.remove('is-boing');
      void cat.offsetWidth;
      cat.classList.add('is-boing');
      var particle = document.createElement('span');
      particle.className = 'cat-particle';
      particle.setAttribute('aria-hidden', 'true');
      particle.textContent = reaction[1];
      particle.style.left = (25 + Math.random() * 50) + '%';
      cat.appendChild(particle);
      setTimeout(function () { particle.remove(); }, 1050);
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () {
        CAT_EXPRS.forEach(function (c) { cat.classList.remove(c); });
        if (base) cat.classList.add('expr-' + base);
      }, 1900);
    });
  });

  // ---- Search My Tasks (#my-task-search) -------------------------------------------
  var taskSearch = document.getElementById('my-task-search');
  if (taskSearch) {
    var emptyNotice = document.getElementById('my-task-search-empty');
    taskSearch.addEventListener('input', function () {
      var q = taskSearch.value.trim().toLowerCase();
      var visibleTotal = 0;
      $$('.task-list').forEach(function (list) {
        var rows = $$('.task-row', list);
        var visibleInGroup = 0;
        rows.forEach(function (row) {
          var match = !q || row.textContent.toLowerCase().indexOf(q) !== -1;
          row.hidden = !match;
          if (match) { visibleInGroup += 1; visibleTotal += 1; }
        });
        var section = list.closest('.card');
        if (section) section.hidden = (q !== '' && visibleInGroup === 0);
      });
      if (emptyNotice) emptyNotice.hidden = !(q !== '' && visibleTotal === 0);
    });
  }

  // ---- Discussion Character Counter ([data-char-counter]) --------------------------
  $$('[data-char-counter]').forEach(function (field) {
    var form = field.closest('form');
    var countEl = form ? form.querySelector('[data-char-count]') : null;
    if (!countEl) return;
    var counterWrap = countEl.closest('.character-counter');
    var maxLen = parseInt(field.getAttribute('maxlength') || '500', 10) || 500;
    var update = function () {
      var len = field.value.length;
      countEl.textContent = String(len);
      if (counterWrap) counterWrap.classList.toggle('is-near-limit', len >= maxLen - 50);
    };
    field.addEventListener('input', update);
    update();
  });
})();
