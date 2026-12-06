/* Maskot Kucing Interaktif ANTI MATIL (Vanilla JS ringan, tanpa framework) */
(function () {
  const widget = document.getElementById("cat-mascot");
  if (!widget) return;

  const catBtn = document.getElementById("cat-avatar-btn");
  const bubble = document.getElementById("cat-bubble");
  const msgEl = document.getElementById("cat-msg");
  const petBtn = document.getElementById("cat-pet-btn");
  const tipBtn = document.getElementById("cat-tip-btn");
  const closeBtn = document.getElementById("cat-close-btn");
  const petCountEl = document.getElementById("cat-pet-count");
  const particlesEl = document.getElementById("cat-particles");
  const leftPupil = document.getElementById("cat-pupil-l");
  const rightPupil = document.getElementById("cat-pupil-r");

  let tips = [];
  try {
    tips = JSON.parse(widget.dataset.tips || "[]");
  } catch (_) {
    tips = [];
  }
  if (!tips.length) {
    tips = ["Meow~ Aku siap nemenin proyek kelompokmu!"];
  }

  const petLines = [
    "Purr~ Enak banget dielus! Semangat ya ngerjain tugasnya!",
    "Meow~ Makasih elusannya! Jangan lupa istirahat sebentar ya.",
    "Hehe geli~ Aku jagain biar beban tim tetap adil!",
    "Purrr... kalau ada yang overload langsung pencet Auto-Balance ya!",
    "Nyann~ Tim kompak = nilai A, semangat terus!",
  ];

  let tipIdx = 0;
  let petIdx = 0;
  let petTotal = parseInt(localStorage.getItem("antimatil_cat_pets") || "0", 10) || 0;
  let happyTimer = null;

  if (petCountEl) petCountEl.textContent = String(petTotal);

  function spawnParticle(symbol) {
    if (!particlesEl) return;
    const span = document.createElement("span");
    span.className = "cat-particle";
    span.textContent = symbol;
    span.style.left = (20 + Math.random() * 60) + "%";
    particlesEl.appendChild(span);
    window.setTimeout(function () {
      span.remove();
    }, 1050);
  }

  function triggerHappy(message) {
    if (msgEl && message) msgEl.textContent = message;
    if (bubble) bubble.classList.remove("is-hidden");

    widget.classList.add("is-happy");
    widget.classList.remove("is-boing");
    void widget.offsetWidth; // restart bounce animation
    widget.classList.add("is-boing");

    spawnParticle("♥");
    window.setTimeout(function () {
      spawnParticle("✦");
    }, 140);

    if (happyTimer) window.clearTimeout(happyTimer);
    happyTimer = window.setTimeout(function () {
      widget.classList.remove("is-happy");
    }, 1800);
  }

  function petCat() {
    petTotal += 1;
    localStorage.setItem("antimatil_cat_pets", String(petTotal));
    if (petCountEl) petCountEl.textContent = String(petTotal);

    const line = petLines[petIdx % petLines.length];
    petIdx += 1;
    triggerHappy(line);
  }

  function nextTip() {
    const line = tips[tipIdx % tips.length];
    tipIdx += 1;
    if (msgEl) msgEl.textContent = line;
    if (bubble) bubble.classList.remove("is-hidden");
    widget.classList.remove("is-boing");
    void widget.offsetWidth;
    widget.classList.add("is-boing");
    spawnParticle("✦");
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

  if (petBtn) {
    petBtn.addEventListener("click", petCat);
  }
  if (tipBtn) {
    tipBtn.addEventListener("click", nextTip);
  }
  if (closeBtn && bubble) {
    closeBtn.addEventListener("click", function () {
      bubble.classList.add("is-hidden");
    });
  }

  // Mata kucing mengikuti arah kursor secara halus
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
