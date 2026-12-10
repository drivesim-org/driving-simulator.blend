(() => {
  const REPO_BASE = "https://github.com/drivesim-org/driving-simulator.blend";
  const SUPPORTED_LANGS = ["en", "de", "ru", "es", "fr"];

  const IMAGES = [
    { file: "01_front34.jpg",        cat: "ext" },
    { file: "02_rear34.jpg",         cat: "ext" },
    { file: "03_side_ortho.jpg",     cat: "ext" },
    { file: "04_all_6_open.jpg",     cat: "ext" },
    { file: "05_front_ortho.jpg",    cat: "macro" },
    { file: "06_rear_ortho.jpg",     cat: "macro" },
    { file: "07_headlight.jpg",      cat: "macro" },
    { file: "08_taillight.jpg",      cat: "macro" },
    { file: "09_wheel_brake.jpg",    cat: "macro" },
    { file: "10_cockpit.jpg",        cat: "int" },
    { file: "11_door_card.jpg",      cat: "int" },
    { file: "12_seats_salon.jpg",    cat: "int" },
    { file: "13_trunk_open.jpg",     cat: "int" },
    { file: "14_engine_bay.jpg",     cat: "mech" },
    { file: "15_engine_cutaway.jpg", cat: "mech" },
    { file: "16_gearbox_cutaway.jpg",cat: "mech" },
    { file: "17_underbody.jpg",      cat: "mech" }
  ];

  const MODEL_PATHS = {
    passat_3bg: {
      assetDir: "assets/passat_3bg",
      dir: "models/vw_passat_b5_gp_3bg",
      blend: "VW_Passat_B5_GP_3BG_19TDI_Highline.blend",
      glb: "export/VW_Passat_B5_GP_3BG_19TDI_Highline.glb",
      fbx: "export/VW_Passat_B5_GP_3BG_19TDI_Highline.fbx"
    },
    passat_3b: {
      assetDir: "assets/passat_3b",
      dir: "models/vw_passat_b5_3b",
      blend: "VW_Passat_B5_3B_1998_19TDI.blend",
      glb: "export/VW_Passat_B5_3B_1998_19TDI.glb",
      fbx: "export/VW_Passat_B5_3B_1998_19TDI.fbx"
    },
    bora_1j2: {
      assetDir: "assets/bora_1j2",
      dir: "models/vw_bora_1j2",
      blend: "VW_Bora_1J2_1999_19TDI.blend",
      glb: "export/VW_Bora_1J2_1999_19TDI.glb",
      fbx: "export/VW_Bora_1J2_1999_19TDI.fbx"
    },
    golf4_variant: {
      assetDir: "assets/golf4_variant",
      dir: "models/vw_golf_iv_variant_1j5",
      blend: "VW_Golf_IV_Variant_1999_19TDI.blend",
      glb: "export/VW_Golf_IV_Variant_1999_19TDI.glb",
      fbx: "export/VW_Golf_IV_Variant_1999_19TDI.fbx"
    },
    polo_6n2: {
      assetDir: "assets/polo_6n2",
      dir: "models/vw_polo_iii_6n2",
      blend: "VW_Polo_III_6N2_2000_14TDI.blend",
      glb: "export/VW_Polo_III_6N2_2000_14TDI.glb",
      fbx: "export/VW_Polo_III_6N2_2000_14TDI.fbx"
    },
    polo_6n: {
      assetDir: "assets/polo_6n",
      dir: "models/vw_polo_iii_6n",
      blend: "VW_Polo_III_6N_1998_19SDI.blend",
      glb: "export/VW_Polo_III_6N_1998_19SDI.glb",
      fbx: "export/VW_Polo_III_6N_1998_19SDI.fbx"
    }
  };

  const MODEL_ORDER = ["passat_3bg", "passat_3b", "bora_1j2", "golf4_variant", "polo_6n2", "polo_6n"];

  let currentLang = detectInitialLang();
  let currentModel = "passat_3bg";
  let currentCat = "all";
  let currentSlide = 0;

  function detectInitialLang() {
    const params = new URLSearchParams(window.location.search);
    const qLang = (params.get("lang") || "").toLowerCase().slice(0, 2);
    if (SUPPORTED_LANGS.includes(qLang)) return qLang;

    try {
      const saved = localStorage.getItem("drivesim_blend_lang");
      if (saved && SUPPORTED_LANGS.includes(saved)) return saved;
    } catch (_) {}

    const browserLangs = navigator.languages && navigator.languages.length
      ? navigator.languages
      : [navigator.language || "en"];
    for (const raw of browserLangs) {
      const code = String(raw || "").toLowerCase().slice(0, 2);
      if (SUPPORTED_LANGS.includes(code)) return code;
    }
    return "en";
  }

  function t() {
    return window.DRIVESIM_I18N[currentLang] || window.DRIVESIM_I18N.en;
  }

  function getFilteredImages() {
    return IMAGES.map((item, idx) => ({ ...item, origIdx: idx }))
      .filter((item) => currentCat === "all" || item.cat === currentCat);
  }

  function setLang(lang, persist = true) {
    if (!SUPPORTED_LANGS.includes(lang)) lang = "en";
    currentLang = lang;
    document.documentElement.lang = lang;
    if (persist) {
      try { localStorage.setItem("drivesim_blend_lang", lang); } catch (_) {}
      const url = new URL(window.location.href);
      url.searchParams.set("lang", lang);
      window.history.replaceState({}, "", url.toString());
    }
    renderAll();
  }

  function applyStaticTranslations() {
    const dict = t();
    document.title = dict.pageTitle;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (dict[key] !== undefined) el.textContent = dict[key];
    });
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.lang === currentLang);
    });
  }

  function renderFleetCards() {
    const dict = t();
    const grid = document.getElementById("fleet-grid");
    grid.innerHTML = "";
    MODEL_ORDER.forEach((key) => {
      const m = dict.models[key];
      const mp = MODEL_PATHS[key];
      const card = document.createElement("article");
      card.className = "fleet-card" + (key === currentModel ? " active" : "");
      card.innerHTML = `
        <div class="fleet-thumb">
          <img src="${mp.assetDir}/01_front34.jpg" alt="${m.title}" loading="lazy">
          <span class="fleet-tag">${m.tag}</span>
        </div>
        <div class="fleet-body">
          <h3>${m.title}</h3>
          <p class="fleet-meta">${m.summary}</p>
          <div class="fleet-stats">
            <span class="stat-pill">${m.plate}</span>
            <span class="stat-pill">${m.meshes}</span>
          </div>
        </div>
      `;
      card.addEventListener("click", () => {
        currentModel = key;
        currentCat = "all";
        currentSlide = 0;
        renderFleetCards();
        renderModelTabs();
        renderShowcase();
        document.getElementById("showcases").scrollIntoView({ behavior: "smooth" });
      });
      grid.appendChild(card);
    });
  }

  function renderComparisonTable() {
    const dict = t();
    const tbody = document.getElementById("compare-tbody");
    tbody.innerHTML = dict.cmpRows.map(
      (r) => `<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td></tr>`
    ).join("");
    const poloTbody = document.getElementById("compare-polo-tbody");
    if (poloTbody && dict.cmpPoloRows) {
      poloTbody.innerHTML = dict.cmpPoloRows.map(
        (r) => `<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td></tr>`
      ).join("");
    }
  }

  function renderModelTabs() {
    const dict = t();
    const container = document.getElementById("model-tabs");
    container.innerHTML = "";
    MODEL_ORDER.forEach((key) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "tab-btn" + (key === currentModel ? " active" : "");
      btn.textContent = dict.models[key].shortName;
      btn.addEventListener("click", () => {
        currentModel = key;
        currentCat = "all";
        currentSlide = 0;
        renderFleetCards();
        renderModelTabs();
        renderShowcase();
      });
      container.appendChild(btn);
    });
  }

  function renderShowcase() {
    const dict = t();
    const m = dict.models[currentModel];
    const mp = MODEL_PATHS[currentModel];
    const list = getFilteredImages();
    if (currentSlide >= list.length) currentSlide = 0;
    if (currentSlide < 0) currentSlide = list.length - 1;

    const item = list[currentSlide];
    const imgSrc = `${mp.assetDir}/${item.file}`;
    const caption = dict.captions[item.origIdx];

    const stageImg = document.getElementById("stage-img");
    stageImg.src = imgSrc;
    stageImg.alt = `${m.title} — ${caption}`;
    document.getElementById("stage-caption").textContent = caption;
    document.getElementById("stage-counter").textContent = `${currentSlide + 1} / ${list.length}`;

    // Category filter pills
    const catContainer = document.getElementById("cat-pills");
    const cats = [
      ["all", dict.catAll],
      ["ext", dict.catExt],
      ["macro", dict.catMacro],
      ["int", dict.catInt],
      ["mech", dict.catMech]
    ];
    catContainer.innerHTML = "";
    cats.forEach(([cid, label]) => {
      const p = document.createElement("button");
      p.type = "button";
      p.className = "cat-pill" + (cid === currentCat ? " active" : "");
      p.textContent = label;
      p.addEventListener("click", () => {
        currentCat = cid;
        currentSlide = 0;
        renderShowcase();
      });
      catContainer.appendChild(p);
    });

    // Thumbnails
    const strip = document.getElementById("thumb-strip");
    strip.innerHTML = "";
    list.forEach((im, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "thumb-item" + (i === currentSlide ? " active" : "");
      btn.title = dict.captions[im.origIdx];
      btn.innerHTML = `<img src="${mp.assetDir}/${im.file}" alt="${dict.captions[im.origIdx]}" loading="lazy">`;
      btn.addEventListener("click", () => {
        currentSlide = i;
        renderShowcase();
      });
      strip.appendChild(btn);
    });

    // Spec panel
    const panel = document.getElementById("info-panel");
    const rawBase = `${REPO_BASE}/raw/main/${mp.dir}`;
    const treeBase = `${REPO_BASE}/tree/main/${mp.dir}`;
    panel.innerHTML = `
      <div>
        <h3>${m.title}</h3>
        <p class="info-desc">${m.summary}</p>
      </div>
      <div class="spec-list">
        <div class="spec-row"><span class="spec-k">${dict.specBody}</span><span class="spec-v">${m.body}</span></div>
        <div class="spec-row"><span class="spec-k">${dict.specEngine}</span><span class="spec-v">${m.engine}</span></div>
        <div class="spec-row"><span class="spec-k">${dict.specPaint}</span><span class="spec-v">${m.paint}</span></div>
        <div class="spec-row"><span class="spec-k">${dict.specCabin}</span><span class="spec-v">${m.cabin}</span></div>
        <div class="spec-row"><span class="spec-k">${dict.specWheels}</span><span class="spec-v">${m.wheels}</span></div>
        <div class="spec-row"><span class="spec-k">${dict.specPlate}</span><span class="spec-v">${m.plate}</span></div>
        <div class="spec-row"><span class="spec-k">${dict.specMeshes}</span><span class="spec-v">${m.meshes}</span></div>
        <div class="spec-row"><span class="spec-k">${dict.specBranding}</span><span class="spec-v">${m.branding}</span></div>
      </div>
      <div class="download-group">
        <div class="download-group-title">${dict.downloadsTitle}</div>
        <div class="download-links">
          <a class="btn btn-primary btn-sm" href="${rawBase}/${mp.blend}">${dict.btnBlend}</a>
          <a class="btn btn-sm" href="${rawBase}/${mp.glb}">${dict.btnGlb}</a>
          <a class="btn btn-sm" href="${rawBase}/${mp.fbx}">${dict.btnFbx}</a>
          <a class="btn btn-sm" href="${treeBase}" target="_blank" rel="noopener">${dict.btnPy}</a>
        </div>
      </div>
    `;

    // Keep lightbox synchronized if open
    const lb = document.getElementById("lightbox");
    if (lb.classList.contains("open")) {
      document.getElementById("lightbox-img").src = imgSrc;
      document.getElementById("lightbox-caption").textContent = `${m.shortName} — ${caption} (${currentSlide + 1}/${list.length})`;
    }
  }

  function stepSlide(delta) {
    const list = getFilteredImages();
    currentSlide = (currentSlide + delta + list.length) % list.length;
    renderShowcase();
  }

  function setupCompareSliders() {
    document.querySelectorAll(".compare-slider-box").forEach((box) => {
      const range = box.querySelector(".compare-range");
      const overlay = box.querySelector(".compare-overlay");
      const overlayImg = overlay.querySelector("img");
      const handle = box.querySelector(".compare-handle");

      const update = () => {
        const pct = Number(range.value);
        overlay.style.width = `${pct}%`;
        handle.style.left = `${pct}%`;
        overlayImg.style.width = `${box.clientWidth}px`;
      };

      range.addEventListener("input", update);
      window.addEventListener("resize", update);
      // Wait for layout pass
      requestAnimationFrame(update);
    });
  }

  function setupLightbox() {
    const lb = document.getElementById("lightbox");
    const stageImg = document.getElementById("stage-img");
    const closeBtn = document.getElementById("lightbox-close");
    const prevBtn = document.getElementById("lightbox-prev");
    const nextBtn = document.getElementById("lightbox-next");

    stageImg.addEventListener("click", () => {
      lb.classList.add("open");
      renderShowcase();
    });
    closeBtn.addEventListener("click", () => lb.classList.remove("open"));
    lb.addEventListener("click", (e) => {
      if (e.target === lb) lb.classList.remove("open");
    });
    prevBtn.addEventListener("click", (e) => { e.stopPropagation(); stepSlide(-1); });
    nextBtn.addEventListener("click", (e) => { e.stopPropagation(); stepSlide(1); });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && lb.classList.contains("open")) {
        lb.classList.remove("open");
      } else if (e.key === "ArrowLeft") {
        stepSlide(-1);
      } else if (e.key === "ArrowRight") {
        stepSlide(1);
      }
    });
  }

  function renderAll() {
    applyStaticTranslations();
    renderFleetCards();
    renderComparisonTable();
    renderModelTabs();
    renderShowcase();
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => setLang(btn.dataset.lang, true));
    });
    document.getElementById("stage-prev").addEventListener("click", () => stepSlide(-1));
    document.getElementById("stage-next").addEventListener("click", () => stepSlide(1));

    setLang(currentLang, false);
    setupCompareSliders();
    setupLightbox();
  });
})();
