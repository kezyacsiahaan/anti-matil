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

  const isSigned = widget.dataset.signed === "1";
  let catName = (widget.dataset.catName || "Cungpruy").trim() || "Cungpruy";

  // Untuk pengunjung yang belum login, pakai nama custom dari localStorage jika ada
  if (!isSigned) {
    try {
      const savedName = (localStorage.getItem("antimatil_cat_name") || "").trim();
      if (savedName) {
        catName = savedName.slice(0, 24);
        applyCatNameUI(catName);
      }
    } catch (_) {
      // Abaikan jika storage diblokir
    }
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

  const ALL_EXPRS = ["expr-happy", "expr-star", "expr-shy"];
  let tipIdx = 0;
  let petIdx = 0;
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

  function showExpression(exprClass, symbol, message) {
    if (msgEl && message) msgEl.textContent = message;
    if (bubble) bubble.classList.remove("is-hidden");

    ALL_EXPRS.forEach(function (c) {
      widget.classList.remove(c);
    });
    if (exprClass) widget.classList.add(exprClass);

    widget.classList.remove("is-boing");
    void widget.offsetWidth;
    widget.classList.add("is-boing");

    spawnParticle(symbol || "♥");
    window.setTimeout(function () {
      spawnParticle("✦");
    }, 140);

    if (exprTimer) window.clearTimeout(exprTimer);
    exprTimer = window.setTimeout(function () {
      ALL_EXPRS.forEach(function (c) {
        widget.classList.remove(c);
      });
    }, 1900);
  }

  function petCat() {
    petTotal += 1;
    localStorage.setItem("antimatil_cat_pets", String(petTotal));
    if (petCountEl) petCountEl.textContent = String(petTotal);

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
      try {
        localStorage.setItem("antimatil_cat_name", nextName);
      } catch (_) {}
      applyCatNameUI(nextName);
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
