/* Maskot Kucing Interaktif — ANTI MATIL (Vanilla JS ringan) */
(function () {
  const widget = document.getElementById("cat-mascot");
  if (!widget) return;

  const catBtn = document.getElementById("cat-avatar-btn");
  const bubble = document.getElementById("cat-bubble");
  const msgEl = document.getElementById("cat-msg");
  const petBtn = document.getElementById("cat-pet-btn");
  const tipBtn = document.getElementById("cat-tip-btn");
  const closeBtn = document.getElementById("cat-close-btn");
  const renameBtn = document.getElementById("cat-rename-btn");
  const renameForm = document.getElementById("cat-rename-form");
  const renameInput = document.getElementById("cat-rename-input");
  const nameLabelEl = document.getElementById("cat-name-label");
  const petCountEl = document.getElementById("cat-pet-count");
  const particlesEl = document.getElementById("cat-particles");
  const leftPupil = document.getElementById("cat-pupil-l");
  const rightPupil = document.getElementById("cat-pupil-r");

  const VALID_COLORS = ["oren", "tuxedo", "abu", "putih", "cokelat", "matcha", "stroberi"];
  const isSigned = widget.dataset.signed === "1";
  let catName = (widget.dataset.catName || "Cungpruy").trim() || "Cungpruy";
  let catColor = VALID_COLORS.indexOf(widget.dataset.catColor) !== -1 ? widget.dataset.catColor : "oren";

  function applyCatColorUI(color) {
    if (VALID_COLORS.indexOf(color) === -1) return;
    catColor = color;
    widget.dataset.catColor = color;
    VALID_COLORS.forEach(function (c) {
      document.body.classList.remove("cat-theme-" + c);
    });
    document.body.classList.add("cat-theme-" + color);
    document.querySelectorAll('input[data-cat-color-pick="' + color + '"]').forEach(function (inp) {
      inp.checked = true;
    });
  }

  function applyCatNameUI(name) {
    catName = name;
    widget.dataset.catName = name;
    widget.setAttribute("aria-label", "Maskot Kucing " + name + " ANTI MATIL");
    if (nameLabelEl) nameLabelEl.textContent = name + " • PENJAGA TIM";
    if (catBtn) {
      catBtn.title = "Klik untuk mengelus " + name + "!";
      catBtn.setAttribute("aria-label", "Elus " + name);
    }
    if (renameInput) renameInput.value = name;
  }

  // Untuk pengunjung yang belum login, pakai nama & warna custom dari localStorage jika ada
  if (!isSigned) {
    try {
      const savedName = (localStorage.getItem("antimatil_cat_name") || "").trim();
      if (savedName) applyCatNameUI(savedName.slice(0, 24));
      const savedColor = (localStorage.getItem("antimatil_cat_color") || "").trim();
      if (VALID_COLORS.indexOf(savedColor) !== -1) applyCatColorUI(savedColor);
    } catch (_) {}
  }

  let tips = [];
  try {
    tips = JSON.parse(widget.dataset.tips || "[]");
  } catch (_) {
    tips = [];
  }
  if (!tips.length) {
    tips = ["Meow~ " + catName + " siap nemenin proyek kelompokmu!"];
  }

  function getPetReactions() {
    return [
      { expr: "expr-happy", symbol: "♥", text: "Meow~ Makasih elusannya! Jangan lupa istirahat sebentar ya." },
      { expr: "expr-star",  symbol: "★", text: "Wah semangat banget! " + catName + " ikut senang liat tim kalian!" },
      { expr: "expr-shy",   symbol: "♪", text: "Hehe geli tau~ " + catName + " jagain biar beban tim tetap adil!" },
      { expr: "expr-happy", symbol: "♥", text: "Purrr... kalau ada yang overload langsung pencet Auto-Balance ya!" },
      { expr: "expr-star",  symbol: "✦", text: "Nyann~ Tim kompak = nilai A, semangat terus ngerjain tugasnya!" },
    ];
  }

  function getGrumpyReactions() {
    return [
      "HISS!! Kebanyakan dielus! Ngerjain tugas dulu sana, jangan ganggu " + catName + "!",
      "MEOW!! Stop dulu elusnya! " + catName + " lagi ngambek nih!",
      "Kena cakar nih lama-lama!! Kasih jeda bentar biar " + catName + " baikan!",
      "Hmph! " + catName + " bukan squishy ya! Tunggu 5 detik baru elus lagi!",
    ];
  }

  const ALL_EXPRS = ["expr-happy", "expr-star", "expr-shy", "expr-grumpy"];
  let tipIdx = 0;
  let petIdx = 0;
  let grumpyIdx = 0;
  let petStreak = 0;
  let streakTimer = null;
  let petTotal = parseInt(localStorage.getItem("antimatil_cat_pets") || "0", 10) || 0;
  let exprTimer = null;

  if (petCountEl) petCountEl.textContent = String(petTotal);

  function spawnParticle(symbol) {
    if (!particlesEl) return;
    const span = document.createElement("span");
    span.className = "cat-particle";
    span.textContent = symbol;
    span.style.left = (18 + Math.random() * 64) + "%";
    particlesEl.appendChild(span);
    window.setTimeout(function () {
      span.remove();
    }, 1050);
  }

  function showExpression(exprClass, symbol, message, durationMs) {
    if (msgEl && message) msgEl.textContent = message;
    if (bubble) bubble.classList.remove("is-hidden");

    ALL_EXPRS.forEach(function (c) {
      widget.classList.remove(c);
    });
    if (exprClass) widget.classList.add(exprClass);

    const animCls = exprClass === "expr-grumpy" ? "is-shake" : "is-boing";
    widget.classList.remove("is-boing", "is-shake");
    void widget.offsetWidth;
    widget.classList.add(animCls);

    spawnParticle(symbol || "♥");
    window.setTimeout(function () {
      spawnParticle(exprClass === "expr-grumpy" ? "!" : "✦");
    }, 140);

    if (exprTimer) window.clearTimeout(exprTimer);
    exprTimer = window.setTimeout(function () {
      ALL_EXPRS.forEach(function (c) {
        widget.classList.remove(c);
      });
    }, durationMs || 1900);
  }

  function petCat() {
    petTotal += 1;
    petStreak += 1;
    localStorage.setItem("antimatil_cat_pets", String(petTotal));
    if (petCountEl) petCountEl.textContent = String(petTotal);

    // Kalau dibiarkan istirahat 4.5 detik, kucing tenang & baikan lagi
    if (streakTimer) window.clearTimeout(streakTimer);
    streakTimer = window.setTimeout(function () {
      petStreak = 0;
    }, 4500);

    if (petStreak === 5) {
      showExpression(
        "expr-grumpy",
        "!",
        "Hmph... udah cukup ya elusnya, bulu " + catName + " mulai kusut nih!",
        2600
      );
      return;
    }

    if (petStreak >= 6) {
      const grumpyLines = getGrumpyReactions();
      const line = grumpyLines[grumpyIdx % grumpyLines.length];
      grumpyIdx += 1;
      showExpression("expr-grumpy", "💢", line, 3200);
      return;
    }

    const reactions = getPetReactions();
    const reaction = reactions[petIdx % reactions.length];
    petIdx += 1;
    showExpression(reaction.expr, reaction.symbol, reaction.text);
  }

  function nextTip() {
    const line = tips[tipIdx % tips.length];
    tipIdx += 1;
    showExpression("expr-star", "✦", line);
  }

  // Live preview warna kucing saat swatch diklik (di balon maupun halaman Settings)
  document.querySelectorAll("input[data-cat-color-pick]").forEach(function (inp) {
    inp.addEventListener("change", function () {
      applyCatColorUI(inp.value);
      widget.classList.remove("is-boing");
      void widget.offsetWidth;
      widget.classList.add("is-boing");
      spawnParticle("✦");
    });
  });

  if (renameBtn && renameForm) {
    renameBtn.addEventListener("click", function () {
      const hidden = renameForm.classList.toggle("is-hidden");
      if (!hidden && renameInput) {
        renameInput.focus();
        renameInput.select();
      }
    });
  }

  if (renameForm && !isSigned) {
    renameForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const nextName = (renameInput ? renameInput.value : "").trim().slice(0, 24);
      if (!nextName) return;
      const checkedColor = renameForm.querySelector('input[name="cat_color"]:checked');
      const nextColor = checkedColor ? checkedColor.value : catColor;
      try {
        localStorage.setItem("antimatil_cat_name", nextName);
        localStorage.setItem("antimatil_cat_color", nextColor);
      } catch (_) {}
      applyCatNameUI(nextName);
      applyCatColorUI(nextColor);
      renameForm.classList.add("is-hidden");
      showExpression("expr-star", "♥", "Meow~ Sekarang panggil aku " + nextName + " ya!");
    });
  }

  if (catBtn) {
    catBtn.addEventListener("click", function () {
      if (bubble && bubble.classList.contains("is-hidden")) {
        bubble.classList.remove("is-hidden");
        nextTip();
      } else {
        petCat();
      }
    });
  }

  if (petBtn) petBtn.addEventListener("click", petCat);
  if (tipBtn) tipBtn.addEventListener("click", nextTip);
  if (closeBtn && bubble) {
    closeBtn.addEventListener("click", function () {
      bubble.classList.add("is-hidden");
    });
  }

  // Mata kucing bergerak mengikuti arah kursor secara halus
  if (leftPupil && rightPupil && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.addEventListener("mousemove", function (e) {
      const rect = catBtn ? catBtn.getBoundingClientRect() : widget.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const angle = Math.atan2(e.clientY - cy, e.clientX - cx);
      const dist = Math.min(2.6, Math.hypot(e.clientX - cx, e.clientY - cy) / 90);
      const dx = (Math.cos(angle) * dist).toFixed(2);
      const dy = (Math.sin(angle) * dist).toFixed(2);
      const transform = "translate(" + dx + "px, " + dy + "px)";
      leftPupil.style.transform = transform;
      rightPupil.style.transform = transform;
    });
  }
})();
