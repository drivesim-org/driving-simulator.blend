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

  const GROUP_ORDER = ["all", "vw", "audi", "bmw", "mb", "opel", "transit", "utility"];

  const MODEL_PATHS = {
    // Volkswagen (9)
    passat_3bg: {
      group: "vw",
      assetDir: "assets/passat_3bg",
      dir: "models/vw_passat_b5_gp_3bg",
      blend: "VW_Passat_B5_GP_3BG_19TDI_Highline.blend",
      glb: "export/VW_Passat_B5_GP_3BG_19TDI_Highline.glb",
      fbx: "export/VW_Passat_B5_GP_3BG_19TDI_Highline.fbx"
    },
    passat_3b: {
      group: "vw",
      assetDir: "assets/passat_3b",
      dir: "models/vw_passat_b5_3b",
      blend: "VW_Passat_B5_3B_1998_19TDI.blend",
      glb: "export/VW_Passat_B5_3B_1998_19TDI.glb",
      fbx: "export/VW_Passat_B5_3B_1998_19TDI.fbx"
    },
    bora_1j2: {
      group: "vw",
      assetDir: "assets/bora_1j2",
      dir: "models/vw_bora_1j2",
      blend: "VW_Bora_1J2_1999_19TDI.blend",
      glb: "export/VW_Bora_1J2_1999_19TDI.glb",
      fbx: "export/VW_Bora_1J2_1999_19TDI.fbx"
    },
    golf4_variant: {
      group: "vw",
      assetDir: "assets/golf4_variant",
      dir: "models/vw_golf_iv_variant_1j5",
      blend: "VW_Golf_IV_Variant_1999_19TDI.blend",
      glb: "export/VW_Golf_IV_Variant_1999_19TDI.glb",
      fbx: "export/VW_Golf_IV_Variant_1999_19TDI.fbx"
    },
    polo_6n2: {
      group: "vw",
      assetDir: "assets/polo_6n2",
      dir: "models/vw_polo_iii_6n2",
      blend: "VW_Polo_III_6N2_2000_14TDI.blend",
      glb: "export/VW_Polo_III_6N2_2000_14TDI.glb",
      fbx: "export/VW_Polo_III_6N2_2000_14TDI.fbx"
    },
    polo_6n: {
      group: "vw",
      assetDir: "assets/polo_6n",
      dir: "models/vw_polo_iii_6n",
      blend: "VW_Polo_III_6N_1998_19SDI.blend",
      glb: "export/VW_Polo_III_6N_1998_19SDI.glb",
      fbx: "export/VW_Polo_III_6N_1998_19SDI.fbx"
    },
    lupo_6x: {
      group: "vw",
      assetDir: "assets/lupo_6x",
      dir: "models/vw_lupo_6x",
      blend: "VW_Lupo_6X_1998_14TDI.blend",
      glb: "export/VW_Lupo_6X_1998_14TDI.glb",
      fbx: "export/VW_Lupo_6X_1998_14TDI.fbx"
    },
    vw_t4_1995: {
      group: "vw",
      assetDir: "assets/vw_t4_1995",
      dir: "models/vw_t4_1995",
      blend: "VW_T4_1995_Multivan_25TDI.blend",
      glb: "export/VW_T4_1995_Multivan_25TDI.glb",
      fbx: "export/VW_T4_1995_Multivan_25TDI.fbx"
    },
    vw_sharan_7m: {
      group: "vw",
      assetDir: "assets/vw_sharan_7m",
      dir: "models/vw_sharan_7m",
      blend: "VW_Sharan_I_7M_1997_19TDI.blend",
      glb: "export/VW_Sharan_I_7M_1997_19TDI.glb",
      fbx: "export/VW_Sharan_I_7M_1997_19TDI.fbx"
    },

    // Audi (2)
    audi_a3_8l: {
      group: "audi",
      assetDir: "assets/audi_a3_8l",
      dir: "models/audi_a3_8l",
      blend: "Audi_A3_8L_1999_19TDI.blend",
      glb: "export/Audi_A3_8L_1999_19TDI.glb",
      fbx: "export/Audi_A3_8L_1999_19TDI.fbx"
    },
    audi_a4_b5_avant: {
      group: "audi",
      assetDir: "assets/audi_a4_b5_avant",
      dir: "models/audi_a4_b5_avant",
      blend: "Audi_A4_B5_Avant_1999_19TDI.blend",
      glb: "export/Audi_A4_B5_Avant_1999_19TDI.glb",
      fbx: "export/Audi_A4_B5_Avant_1999_19TDI.fbx"
    },

    // BMW (2)
    bmw_e39_touring: {
      group: "bmw",
      assetDir: "assets/bmw_e39_touring",
      dir: "models/bmw_e39_touring",
      blend: "BMW_E39_Touring_2000_530d.blend",
      glb: "export/BMW_E39_Touring_2000_530d.glb",
      fbx: "export/BMW_E39_Touring_2000_530d.fbx"
    },
    bmw_e38: {
      group: "bmw",
      assetDir: "assets/bmw_e38",
      dir: "models/bmw_e38",
      blend: "BMW_E38_1998_740i.blend",
      glb: "export/BMW_E38_1998_740i.glb",
      fbx: "export/BMW_E38_1998_740i.fbx"
    },

    // Mercedes-Benz Passenger Cars (3)
    mb_w202: {
      group: "mb",
      assetDir: "assets/mb_w202",
      dir: "models/mb_w202",
      blend: "MB_W202_1997_C220CDI.blend",
      glb: "export/MB_W202_1997_C220CDI.glb",
      fbx: "export/MB_W202_1997_C220CDI.fbx"
    },
    mb_w210: {
      group: "mb",
      assetDir: "assets/mb_w210",
      dir: "models/mb_w210",
      blend: "MB_W210_1999_E270CDI.blend",
      glb: "export/MB_W210_1999_E270CDI.glb",
      fbx: "export/MB_W210_1999_E270CDI.fbx"
    },
    mb_w140: {
      group: "mb",
      assetDir: "assets/mb_w140",
      dir: "models/mb_w140",
      blend: "MB_W140_1998_S500.blend",
      glb: "export/MB_W140_1998_S500.glb",
      fbx: "export/MB_W140_1998_S500.fbx"
    },

    // Opel (5)
    opel_astra_g_caravan: {
      group: "opel",
      assetDir: "assets/opel_astra_g_caravan",
      dir: "models/opel_astra_g_caravan",
      blend: "Opel_Astra_G_Caravan_1998_20DTI.blend",
      glb: "export/Opel_Astra_G_Caravan_1998_20DTI.glb",
      fbx: "export/Opel_Astra_G_Caravan_1998_20DTI.fbx"
    },
    opel_zafira_a: {
      group: "opel",
      assetDir: "assets/opel_zafira_a",
      dir: "models/opel_zafira_a",
      blend: "Opel_Zafira_A_1999_20DTI.blend",
      glb: "export/Opel_Zafira_A_1999_20DTI.glb",
      fbx: "export/Opel_Zafira_A_1999_20DTI.fbx"
    },
    opel_vectra_b: {
      group: "opel",
      assetDir: "assets/opel_vectra_b",
      dir: "models/opel_vectra_b",
      blend: "Opel_Vectra_B_1999_20DTI.blend",
      glb: "export/Opel_Vectra_B_1999_20DTI.glb",
      fbx: "export/Opel_Vectra_B_1999_20DTI.fbx"
    },
    opel_corsa_b: {
      group: "opel",
      assetDir: "assets/opel_corsa_b",
      dir: "models/opel_corsa_b",
      blend: "Opel_Corsa_B_1997_15TD.blend",
      glb: "export/Opel_Corsa_B_1997_15TD.glb",
      fbx: "export/Opel_Corsa_B_1997_15TD.fbx"
    },
    opel_omega_b: {
      group: "opel",
      assetDir: "assets/opel_omega_b",
      dir: "models/opel_omega_b",
      blend: "Opel_Omega_B_1999_25V6.blend",
      glb: "export/Opel_Omega_B_1999_25V6.glb",
      fbx: "export/Opel_Omega_B_1999_25V6.fbx"
    },

    // Public Transit & Light Rail (4)
    mb_citaro_o530: {
      group: "transit",
      assetDir: "assets/mb_citaro_o530",
      dir: "models/mb_citaro_o530",
      blend: "MB_Citaro_O530_1998.blend",
      glb: "export/MB_Citaro_O530_1998.glb",
      fbx: "export/MB_Citaro_O530_1998.fbx"
    },
    setra_s315nf: {
      group: "transit",
      assetDir: "assets/setra_s315nf",
      dir: "models/setra_s315nf",
      blend: "Setra_S315NF_1996.blend",
      glb: "export/Setra_S315NF_1996.glb",
      fbx: "export/Setra_S315NF_1996.fbx"
    },
    duewag_n8c: {
      group: "transit",
      assetDir: "assets/duewag_n8c",
      dir: "models/duewag_n8c",
      blend: "DUEWAG_N8C_1986_Tram.blend",
      glb: "export/DUEWAG_N8C_1986_Tram.glb",
      fbx: "export/DUEWAG_N8C_1986_Tram.fbx"
    },
    duewag_ngt6c: {
      group: "transit",
      assetDir: "assets/duewag_ngt6c",
      dir: "models/duewag_ngt6c",
      blend: "DUEWAG_NGT6C_1996_Tram.blend",
      glb: "export/DUEWAG_NGT6C_1996_Tram.glb",
      fbx: "export/DUEWAG_NGT6C_1996_Tram.fbx"
    },

    // Truck, Heavy, Moto & Aviation (6)
    mb_actros_mp1: {
      group: "utility",
      assetDir: "assets/mb_actros_mp1",
      dir: "models/mb_actros_mp1",
      blend: "MB_Actros_MP1_1996_1843.blend",
      glb: "export/MB_Actros_MP1_1996_1843.glb",
      fbx: "export/MB_Actros_MP1_1996_1843.fbx"
    },
    generic_tractor_trailer: {
      group: "utility",
      assetDir: "assets/generic_tractor_trailer",
      dir: "models/generic_tractor_trailer",
      blend: "Generic_Tractor_Trailer.blend",
      glb: "export/Generic_Tractor_Trailer.glb",
      fbx: "export/Generic_Tractor_Trailer.fbx"
    },
    generic_forklift: {
      group: "utility",
      assetDir: "assets/generic_forklift",
      dir: "models/generic_forklift",
      blend: "Generic_Forklift_25t.blend",
      glb: "export/Generic_Forklift_25t.glb",
      fbx: "export/Generic_Forklift_25t.fbx"
    },
    generic_mobile_crane: {
      group: "utility",
      assetDir: "assets/generic_mobile_crane",
      dir: "models/generic_mobile_crane",
      blend: "Generic_Mobile_Crane_50t.blend",
      glb: "export/Generic_Mobile_Crane_50t.glb",
      fbx: "export/Generic_Mobile_Crane_50t.fbx"
    },
    generic_motorcycle: {
      group: "utility",
      assetDir: "assets/generic_motorcycle",
      dir: "models/generic_motorcycle",
      blend: "Generic_Road_Motorcycle_650.blend",
      glb: "export/Generic_Road_Motorcycle_650.glb",
      fbx: "export/Generic_Road_Motorcycle_650.fbx"
    },
    generic_aircraft: {
      group: "utility",
      assetDir: "assets/generic_aircraft",
      dir: "models/generic_aircraft",
      blend: "Generic_Light_Aircraft.blend",
      glb: "export/Generic_Light_Aircraft.glb",
      fbx: "export/Generic_Light_Aircraft.fbx"
    }
  };

  const MODEL_ORDER = Object.keys(MODEL_PATHS);

  let currentLang = detectInitialLang();
  let currentModel = detectInitialModel();
  let currentFleetGroup = "all";
  let currentShowcaseGroup = "all";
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

  function detectInitialModel() {
    const params = new URLSearchParams(window.location.search);
    const qModel = (params.get("model") || "").trim();
    if (qModel && MODEL_PATHS[qModel]) return qModel;
    return "passat_3bg";
  }

  function t() {
    return window.DRIVESIM_I18N[currentLang] || window.DRIVESIM_I18N.en;
  }

  function getModelsInGroup(group) {
    if (group === "all") return MODEL_ORDER;
    return MODEL_ORDER.filter((key) => MODEL_PATHS[key].group === group);
  }

  function getFilteredImages() {
    return IMAGES.map((item, idx) => ({ ...item, origIdx: idx }))
      .filter((item) => currentCat === "all" || item.cat === currentCat);
  }

  function syncUrlParam(key, val) {
    try {
      const url = new URL(window.location.href);
      url.searchParams.set(key, val);
      window.history.replaceState({}, "", url.toString());
    } catch (_) {}
  }

  function setLang(lang, persist = true) {
    if (!SUPPORTED_LANGS.includes(lang)) lang = "en";
    currentLang = lang;
    document.documentElement.lang = lang;
    if (persist) {
      try { localStorage.setItem("drivesim_blend_lang", lang); } catch (_) {}
      syncUrlParam("lang", lang);
    }
    renderAll();
  }

  function selectModel(key, scrollToShowcase = false) {
    if (!MODEL_PATHS[key]) return;
    currentModel = key;
    currentCat = "all";
    currentSlide = 0;
    if (currentShowcaseGroup !== "all" && MODEL_PATHS[key].group !== currentShowcaseGroup) {
      currentShowcaseGroup = MODEL_PATHS[key].group;
    }
    syncUrlParam("model", key);
    renderFleetCards();
    renderShowcaseFilters();
    renderModelTabs();
    renderModelSelect();
    renderShowcase();
    if (scrollToShowcase) {
      document.getElementById("showcases").scrollIntoView({ behavior: "smooth" });
    }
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

  function renderGroupBar(containerId, activeGroup, onSelect) {
    const dict = t();
    const container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = "";
    GROUP_ORDER.forEach((gid) => {
      const count = getModelsInGroup(gid).length;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "group-btn" + (gid === activeGroup ? " active" : "");
      btn.innerHTML = `<span>${dict.groups[gid]}</span><span class="group-count">${count}</span>`;
      btn.addEventListener("click", () => onSelect(gid));
      container.appendChild(btn);
    });
  }

  function renderFleetFilters() {
    renderGroupBar("fleet-filters", currentFleetGroup, (gid) => {
      currentFleetGroup = gid;
      renderFleetFilters();
      renderFleetCards();
    });
  }

  function renderShowcaseFilters() {
    renderGroupBar("showcase-filters", currentShowcaseGroup, (gid) => {
      currentShowcaseGroup = gid;
      const visible = getModelsInGroup(gid);
      if (visible.length && !visible.includes(currentModel)) {
        currentModel = visible[0];
        currentCat = "all";
        currentSlide = 0;
        syncUrlParam("model", currentModel);
      }
      renderShowcaseFilters();
      renderModelTabs();
      renderModelSelect();
      renderFleetCards();
      renderShowcase();
    });
  }

  function renderFleetCards() {
    const dict = t();
    const grid = document.getElementById("fleet-grid");
    grid.innerHTML = "";
    getModelsInGroup(currentFleetGroup).forEach((key) => {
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
      card.addEventListener("click", () => selectModel(key, true));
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

  function renderModelSelect() {
    const dict = t();
    const sel = document.getElementById("model-select");
    if (!sel) return;
    sel.innerHTML = "";
    GROUP_ORDER.filter((g) => g !== "all").forEach((gid) => {
      const og = document.createElement("optgroup");
      og.label = dict.groups[gid];
      getModelsInGroup(gid).forEach((key) => {
        const opt = document.createElement("option");
        opt.value = key;
        opt.textContent = dict.models[key].shortName;
        if (key === currentModel) opt.selected = true;
        og.appendChild(opt);
      });
      sel.appendChild(og);
    });
  }

  function renderModelTabs() {
    const dict = t();
    const container = document.getElementById("model-tabs");
    container.innerHTML = "";
    getModelsInGroup(currentShowcaseGroup).forEach((key) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "tab-btn" + (key === currentModel ? " active" : "");
      btn.textContent = dict.models[key].shortName;
      btn.addEventListener("click", () => selectModel(key, false));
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
    renderFleetFilters();
    renderFleetCards();
    renderComparisonTable();
    renderShowcaseFilters();
    renderModelTabs();
    renderModelSelect();
    renderShowcase();
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => setLang(btn.dataset.lang, true));
    });
    document.getElementById("stage-prev").addEventListener("click", () => stepSlide(-1));
    document.getElementById("stage-next").addEventListener("click", () => stepSlide(1));
    const sel = document.getElementById("model-select");
    if (sel) {
      sel.addEventListener("change", () => selectModel(sel.value, false));
    }

    setLang(currentLang, false);
    setupCompareSliders();
    setupLightbox();
  });
})();
