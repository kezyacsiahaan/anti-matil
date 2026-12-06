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
})();
