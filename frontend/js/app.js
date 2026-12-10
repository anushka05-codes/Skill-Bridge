/**
 * SkillBridge — Frontend Application Controller
 * Connects interactive views, Canvas light-trail animations, Chart.js analytics,
 * and the Flask/Pandas/SQLite REST API.
 */

const state = {
  user: null,
  authenticated: false,
  roles: [],
  currentView: "home",
  analyzerSkills: [
    { name: "Python", proficiency: "Intermediate" },
    { name: "SQL", proficiency: "Intermediate" },
    { name: "Excel", proficiency: "Intermediate" },
    { name: "Power BI", proficiency: "Beginner" },
  ],
  latestAnalysis: null,
  guestCompletedSkills: new Set(),
  roadmapTierFilter: "ALL",
  roadmapSearch: "",
  roadmapStatusFilter: "all",
  careerCategoryFilter: "all",
  careerSearch: "",
  charts: {
    dashCoverage: null,
    dashBreakdown: null,
    analyzer: null,
  },
};

const HERO_PREVIEWS = {
  "data-analyst": {
    score: 68,
    company: "Target: Amazon",
    title: "Data Analyst Readiness",
    status: "Competitive Candidate — 4 priority gaps identified",
    bars: [
      { label: "SQL", pct: 75 },
      { label: "Python", pct: 72 },
      { label: "Statistics", pct: 42 },
      { label: "Power BI", pct: 58 },
    ],
    missing: ["Advanced SQL", "Statistics", "Data Visualization", "Business Intelligence"],
    roadmap: ["Window Functions & CTEs", "Hypothesis Testing Lab", "Executive DAX Dashboard"],
  },
  "software-developer": {
    score: 74,
    company: "Target: Google",
    title: "Software Developer Readiness",
    status: "Strong Foundation — focus on DSA & System Design",
    bars: [
      { label: "JavaScript", pct: 80 },
      { label: "REST APIs", pct: 76 },
      { label: "DSA", pct: 52 },
      { label: "System Design", pct: 35 },
    ],
    missing: ["Data Structures & Algorithms", "System Design", "Docker"],
    roadmap: ["Graph & DP Patterns", "Containerized Flask API", "Scalable Caching Design"],
  },
  "ai-ml-engineer": {
    score: 61,
    company: "Target: Microsoft",
    title: "AI/ML Engineer Readiness",
    status: "Developing Foundation — deepen PyTorch & MLOps",
    bars: [
      { label: "Python", pct: 85 },
      { label: "Machine Learning", pct: 68 },
      { label: "Deep Learning", pct: 44 },
      { label: "NLP & LLMs", pct: 38 },
    ],
    missing: ["Deep Learning", "NLP & LLMs", "Model Deployment", "Docker"],
    roadmap: ["PyTorch Neural Nets", "RAG Pipeline Prototype", "Dockerized Inference API"],
  },
};

// ==================== UTILITIES ====================
function $(id) {
  return document.getElementById(id);
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function showToast(message) {
  const toast = $("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    toast.classList.add("hidden");
  }, 3200);
}

const TOKEN_STORAGE_KEY = "skillbridge_auth_token";

function getApiUrl(path) {
  const base = (window.SKILLBRIDGE_CONFIG && window.SKILLBRIDGE_CONFIG.API_BASE_URL) || "";
  if (!base || path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }
  return `${base}${path}`;
}

function getAuthToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
}

function setAuthToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function apiFetch(url, options = {}) {
  const token = getAuthToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };
  const config = {
    credentials: "include",
    ...options,
    headers,
  };
  const res = await fetch(getApiUrl(url), config);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

function priorityBadgeClass(priority) {
  if (priority === "Critical") return "tag-danger";
  if (priority === "High") return "tag-amber";
  return "tag-neutral";
}

function formatTimeAgo(isoStr) {
  if (!isoStr) return "";
  const dt = new Date(isoStr);
  if (Number.isNaN(dt.getTime())) return isoStr;
  return dt.toLocaleDateString(undefined, { month: "short", day: "numeric" }) +
    " · " +
    dt.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

// ==================== HERO FLOWING LIGHT TRAILS ====================
function initHeroLightTrails() {
  const canvas = $("heroTrailCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  let width = 0;
  let height = 0;
  let t = 0;

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = rect.width || 560;
    height = rect.height || 480;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  resize();
  window.addEventListener("resize", resize);

  const ribbons = [
    { amp: 48, freq: 0.008, speed: 0.016, yRatio: 0.28, color: "rgba(182, 255, 92, 0.36)", width: 2.8, blur: 16 },
    { amp: 62, freq: 0.006, speed: 0.012, yRatio: 0.48, color: "rgba(54, 217, 138, 0.38)", width: 3.4, blur: 20 },
    { amp: 42, freq: 0.01, speed: 0.02, yRatio: 0.68, color: "rgba(182, 255, 92, 0.25)", width: 2.0, blur: 12 },
    { amp: 55, freq: 0.007, speed: -0.014, yRatio: 0.56, color: "rgba(54, 217, 138, 0.22)", width: 1.8, blur: 10 },
  ];

  function draw() {
    ctx.clearRect(0, 0, width, height);
    t += 1;

    ribbons.forEach((r, idx) => {
      ctx.save();
      ctx.beginPath();
      ctx.strokeStyle = r.color;
      ctx.lineWidth = r.width;
      ctx.shadowColor = idx % 2 === 0 ? "#B6FF5C" : "#36D98A";
      ctx.shadowBlur = r.blur;

      const baseY = height * r.yRatio;
      for (let x = 0; x <= width; x += 8) {
        const wave1 = Math.sin(x * r.freq + t * r.speed + idx) * r.amp;
        const wave2 = Math.cos(x * (r.freq * 0.55) - t * (r.speed * 0.8)) * (r.amp * 0.45);
        const y = baseY + wave1 + wave2;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.restore();
    });

    requestAnimationFrame(draw);
  }

  requestAnimationFrame(draw);
}

// ==================== HERO PREVIEW SWITCHER ====================
function renderHeroPreview(roleKey) {
  const data = HERO_PREVIEWS[roleKey] || HERO_PREVIEWS["data-analyst"];
  const ring = $("heroPreviewRing");
  const circumference = 289;
  if (ring) {
    ring.style.strokeDashoffset = String(circumference - (data.score / 100) * circumference);
  }
  $("heroPreviewScore").textContent = `${data.score}%`;
  $("heroPreviewCompany").textContent = data.company;
  $("heroPreviewTitle").textContent = data.title;
  $("heroPreviewStatus").textContent = data.status;

  $("heroPreviewBars").innerHTML = data.bars
    .map(
      (b) => `
      <div class="p-bar-item">
        <span>${escapeHtml(b.label)}</span>
        <div class="p-bar-track"><div class="p-bar-fill" style="width:${b.pct}%"></div></div>
        <span class="mono-muted">${b.pct}%</span>
      </div>`
    )
    .join("");

  $("heroPreviewMissing").innerHTML = data.missing
    .map((m) => `<span class="tag tag-danger">${escapeHtml(m)}</span>`)
    .join("");

  $("heroPreviewRoadmap").innerHTML = data.roadmap
    .map((r) => `<li>${escapeHtml(r)}</li>`)
    .join("");

  document.querySelectorAll("#heroPreviewTabs .preview-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.previewRole === roleKey);
  });
}

// ==================== VIEW ROUTING ====================
function switchView(viewName, scrollTarget = null) {
  const validViews = ["home", "dashboard", "analyzer", "roadmap", "careers", "profile"];
  if (!validViews.includes(viewName)) viewName = "home";

  state.currentView = viewName;
  document.querySelectorAll(".view").forEach((v) => {
    v.classList.toggle("active", v.id === `view-${viewName}`);
  });
  document.querySelectorAll(".nav-link[data-view]").forEach((link) => {
    link.classList.toggle("active", link.dataset.view === viewName);
  });

  // Close mobile drawer if open
  $("mobileDrawer")?.classList.add("hidden");
  $("mobileMenuBtn")?.setAttribute("aria-expanded", "false");

  if (scrollTarget) {
    setTimeout(() => {
      document.getElementById(scrollTarget)?.scrollIntoView({ behavior: "smooth" });
    }, 60);
  } else {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  if (viewName === "dashboard") renderDashboard();
  if (viewName === "roadmap") renderRoadmap();
  if (viewName === "careers") renderCareersGrid();
  if (viewName === "profile") renderProfileView();
}

// ==================== AUTH & SESSION ====================
function syncAuthUI(payload) {
  if (payload && payload.user) {
    state.authenticated = true;
    state.user = payload;
    $("guestActions").classList.add("hidden");
    $("userActions").classList.remove("hidden");

    const initials = payload.user.name
      .split(" ")
      .map((p) => p[0])
      .join("")
      .slice(0, 2)
      .toUpperCase();
    $("navUserAvatar").textContent = initials || "SB";
    $("navUserName").textContent = payload.user.name;
    $("navUserRole").textContent = payload.user.target_role;

    if (Array.isArray(payload.skills) && payload.skills.length > 0) {
      state.analyzerSkills = payload.skills.map((s) => ({
        name: s.name,
        proficiency: s.proficiency || "Intermediate",
      }));
      renderAddedSkills();
    }
    if (payload.live_analysis) {
      state.latestAnalysis = payload.live_analysis;
    }

    // Update mobile drawer auth buttons
    $("mobileAuthFooter").innerHTML = `
      <button type="button" class="btn btn-secondary w-full" id="mobileProfileBtn">My Profile (${escapeHtml(payload.user.name)})</button>
      <button type="button" class="btn btn-ghost w-full" id="mobileLogoutBtn">Logout</button>
    `;
    $("mobileProfileBtn")?.addEventListener("click", () => switchView("profile"));
    $("mobileLogoutBtn")?.addEventListener("click", handleLogout);
  } else {
    state.authenticated = false;
    state.user = null;
    $("guestActions").classList.remove("hidden");
    $("userActions").classList.add("hidden");
    $("mobileAuthFooter").innerHTML = `
      <button type="button" class="btn btn-ghost w-full" id="mobileLoginBtn">Login</button>
      <button type="button" class="btn btn-primary w-full" id="mobileRegisterBtn">Get Started</button>
    `;
    $("mobileLoginBtn")?.addEventListener("click", () => openAuthModal("login"));
    $("mobileRegisterBtn")?.addEventListener("click", () => openAuthModal("register"));
  }
}

async function refreshSession() {
  try {
    const data = await apiFetch("/api/auth/me");
    if (data.authenticated) {
      syncAuthUI(data);
    } else {
      syncAuthUI(null);
    }
  } catch (err) {
    console.warn("Session check skipped:", err);
  }
}

function openAuthModal(mode = "login") {
  $("authModal").classList.remove("hidden");
  setAuthMode(mode);
}

function closeAuthModal() {
  $("authModal").classList.add("hidden");
  $("authError").classList.add("hidden");
}

function setAuthMode(mode) {
  const isRegister = mode === "register";
  document.querySelectorAll(".auth-tab").forEach((t) => {
    t.classList.toggle("active", t.dataset.authMode === mode);
  });
  $("authNameGroup").classList.toggle("hidden", !isRegister);
  $("authGoalGroup").classList.toggle("hidden", !isRegister);
  $("authModalTitle").textContent = isRegister ? "Create Your SkillBridge Account" : "Welcome Back to SkillBridge";
  $("authModalSubtitle").textContent = isRegister
    ? "Save your gap analyses, skill inventory, and learning roadmap."
    : "Access your saved career dashboard and roadmap progress.";
  $("authSubmitBtn").textContent = isRegister ? "Create Free Account" : "Sign In";
  $("authForm").dataset.mode = mode;
  $("authError").classList.add("hidden");
}

async function handleAuthSubmit(e) {
  e.preventDefault();
  const mode = $("authForm").dataset.mode || "login";
  const errBox = $("authError");
  errBox.classList.add("hidden");

  try {
    let payload;
    if (mode === "register") {
      payload = await apiFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          name: $("authName").value.trim(),
          email: $("authEmail").value.trim(),
          password: $("authPassword").value,
          target_role: $("authTargetRole").value,
          dream_company: $("authDreamCompany").value.trim(),
        }),
      });
      showToast("Account created! Welcome to SkillBridge.");
    } else {
      payload = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: $("authEmail").value.trim(),
          password: $("authPassword").value,
        }),
      });
      showToast(`Signed in as ${payload.user.name}`);
    }
    if (payload.token) setAuthToken(payload.token);
    syncAuthUI(payload);
    closeAuthModal();
    switchView("dashboard");
  } catch (err) {
    errBox.textContent = err.message;
    errBox.classList.remove("hidden");
  }
}

async function loginAsDemoStudent() {
  try {
    const payload = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ demo: true }),
    });
    if (payload.token) setAuthToken(payload.token);
    syncAuthUI(payload);
    closeAuthModal();
    showToast("Demo Student Profile active: Aarav Sharma (Data Analyst @ Amazon)");
    switchView("dashboard");
  } catch (err) {
    showToast(err.message);
  }
}

async function handleLogout() {
  try {
    await apiFetch("/api/auth/logout", { method: "POST" });
  } catch (err) {
    console.warn("Logout request warning:", err);
  } finally {
    setAuthToken("");
    syncAuthUI(null);
    showToast("Signed out.");
    switchView("home");
  }
}

// ==================== CAREERS LIBRARY ====================
async function loadRoles() {
  try {
    const data = await apiFetch("/api/roles");
    state.roles = data.roles || [];
    renderHomeCareersPreview();
    renderCareersGrid();
  } catch (err) {
    console.error("Failed to load roles:", err);
  }
}

function createCareerCardHtml(role) {
  const topSkills = role.required_skills.slice(0, 4);
  return `
    <article class="glass-card career-card" data-role-slug="${escapeHtml(role.slug)}">
      <div>
        <div class="career-card-top">
          <span class="tag tag-emerald">${escapeHtml(role.category)}</span>
          <span class="tag tag-lime">${escapeHtml(role.growth_rate)}</span>
        </div>
        <h3>${escapeHtml(role.title)}</h3>
        <p>${escapeHtml(role.description)}</p>
      </div>
      <div>
        <div class="career-stats">
          <span>Salary: <strong>${escapeHtml(role.avg_salary)}</strong></span>
          <span>Demand: <strong>${escapeHtml(role.demand_level)}</strong></span>
        </div>
        <div class="career-skills-preview mt-2">
          ${topSkills.map((s) => `<span class="tag tag-neutral">${escapeHtml(s.name)}</span>`).join("")}
        </div>
      </div>
    </article>
  `;
}

function renderHomeCareersPreview() {
  const container = $("homeCareersPreview");
  if (!container) return;
  const featured = state.roles.slice(0, 3);
  container.innerHTML = featured.map(createCareerCardHtml).join("");
  container.querySelectorAll(".career-card").forEach((card) => {
    card.addEventListener("click", () => openCareerModal(card.dataset.roleSlug));
  });
}

function renderCareersGrid() {
  const grid = $("careersGrid");
  if (!grid) return;

  const q = state.careerSearch.trim().toLowerCase();
  const cat = state.careerCategoryFilter.toLowerCase();

  const filtered = state.roles.filter((r) => {
    const catOk = cat === "all" || r.category.toLowerCase() === cat;
    const qOk =
      !q ||
      r.title.toLowerCase().includes(q) ||
      r.description.toLowerCase().includes(q) ||
      r.required_skills.some((s) => s.name.toLowerCase().includes(q));
    return catOk && qOk;
  });

  if (filtered.length === 0) {
    grid.innerHTML = `<div class="glass-card panel-card"><p class="muted">No careers matched your search criteria.</p></div>`;
    return;
  }

  grid.innerHTML = filtered.map(createCareerCardHtml).join("");
  grid.querySelectorAll(".career-card").forEach((card) => {
    card.addEventListener("click", () => openCareerModal(card.dataset.roleSlug));
  });
}

function openCareerModal(slug) {
  const role = state.roles.find((r) => r.slug === slug);
  if (!role) return;

  const techSkills = role.required_skills.filter((s) => s.category === "Technical");
  const softSkills = role.required_skills.filter((s) => s.category === "Soft");

  $("careerModalBody").innerHTML = `
    <span class="tag tag-emerald">${escapeHtml(role.category)}</span>
    <h2 id="careerModalTitle" class="mt-2">${escapeHtml(role.title)}</h2>
    <p class="muted">${escapeHtml(role.description)}</p>
    <div class="sub-scores">
      <div class="sub-score-pill"><span>Avg Compensation</span><strong>${escapeHtml(role.avg_salary)}</strong></div>
      <div class="sub-score-pill"><span>Market Demand</span><strong>${escapeHtml(role.demand_level)}</strong></div>
      <div class="sub-score-pill"><span>Growth Trend</span><strong>${escapeHtml(role.growth_rate)}</strong></div>
    </div>

    <div class="career-modal-section">
      <h4>Required Technical Skills</h4>
      <div class="quick-pills">
        ${techSkills.map((s) => `<span class="tag tag-lime">${escapeHtml(s.name)} · ${escapeHtml(s.target_level)}</span>`).join("")}
      </div>
      <h4 class="mt-2">Core Soft Skills</h4>
      <div class="quick-pills">
        ${softSkills.map((s) => `<span class="tag tag-neutral">${escapeHtml(s.name)}</span>`).join("")}
      </div>
    </div>

    <div class="career-modal-section">
      <h4>Key Responsibilities</h4>
      <ul>${role.responsibilities.map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul>
    </div>

    <div class="career-modal-section">
      <h4>Career Roadmap</h4>
      <ul>${role.career_roadmap.map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul>
    </div>

    <div class="career-modal-section">
      <h4>Beginner-Friendly Learning Path</h4>
      <ul>${role.beginner_path.map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul>
    </div>

    <div class="modal-footer-actions">
      <button type="button" class="btn btn-primary" id="analyzeThisCareerBtn">Analyze My Fit for ${escapeHtml(role.title)} →</button>
    </div>
  `;

  $("careerModal").classList.remove("hidden");
  $("analyzeThisCareerBtn").addEventListener("click", () => {
    $("careerModal").classList.add("hidden");
    $("targetRoleSelect").value = role.title;
    $("targetRoleInput").classList.add("hidden");
    switchView("analyzer");
  });
}

// ==================== AI SKILL GAP ANALYZER ====================
function renderAddedSkills() {
  const list = $("addedSkillsList");
  $("addedSkillsCount").textContent = String(state.analyzerSkills.length);

  if (state.analyzerSkills.length === 0) {
    list.innerHTML = `<p class="empty-hint">No skills added yet. Add skills above or click "Load Example".</p>`;
    return;
  }

  list.innerHTML = state.analyzerSkills
    .map(
      (s, idx) => `
      <span class="skill-chip">
        <span>${escapeHtml(s.name)}</span>
        <select data-skill-idx="${idx}" aria-label="Proficiency for ${escapeHtml(s.name)}">
          <option value="Beginner" ${s.proficiency === "Beginner" ? "selected" : ""}>Beginner</option>
          <option value="Intermediate" ${s.proficiency === "Intermediate" ? "selected" : ""}>Intermediate</option>
          <option value="Advanced" ${s.proficiency === "Advanced" ? "selected" : ""}>Advanced</option>
        </select>
        <button type="button" class="skill-chip-remove" data-remove-idx="${idx}" aria-label="Remove ${escapeHtml(s.name)}">&times;</button>
      </span>
    `
    )
    .join("");

  list.querySelectorAll("select[data-skill-idx]").forEach((sel) => {
    sel.addEventListener("change", (e) => {
      const idx = Number(e.target.dataset.skillIdx);
      state.analyzerSkills[idx].proficiency = e.target.value;
    });
  });

  list.querySelectorAll("button[data-remove-idx]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      const idx = Number(e.target.dataset.removeIdx);
      state.analyzerSkills.splice(idx, 1);
      renderAddedSkills();
    });
  });
}

function addSkillToBuilder(rawName, proficiency = "Intermediate") {
  const clean = rawName.trim();
  if (!clean) return;
  const exists = state.analyzerSkills.some((s) => s.name.toLowerCase() === clean.toLowerCase());
  if (exists) {
    showToast(`${clean} is already in your skill list.`);
    return;
  }
  state.analyzerSkills.push({ name: clean, proficiency });
  renderAddedSkills();
}

async function runSkillGapAnalysis(e) {
  if (e) e.preventDefault();
  const errBox = $("analyzerError");
  errBox.classList.add("hidden");

  const selectVal = $("targetRoleSelect").value;
  const targetRole = selectVal === "__custom__" ? $("targetRoleInput").value.trim() : selectVal;
  const dreamCompany = $("dreamCompanyInput").value.trim();

  if (!targetRole) {
    errBox.textContent = "Please select or enter a target job role.";
    errBox.classList.remove("hidden");
    return;
  }
  if (state.analyzerSkills.length === 0) {
    errBox.textContent = "Please add at least one current skill before running analysis.";
    errBox.classList.remove("hidden");
    return;
  }

  $("analysisPlaceholder").classList.add("hidden");
  $("analysisOutput").classList.add("hidden");
  $("analysisLoading").classList.remove("hidden");

  try {
    // Brief smooth visual pause for scanning UX while computing real Pandas matrix
    const [resData] = await Promise.all([
      apiFetch("/api/analyze", {
        method: "POST",
        body: JSON.stringify({
          target_role: targetRole,
          dream_company: dreamCompany,
          skills: state.analyzerSkills,
        }),
      }),
      new Promise((resolve) => setTimeout(resolve, 420)),
    ]);

    state.latestAnalysis = resData.analysis;
    renderAnalysisResults(resData.analysis);

    if (state.authenticated) {
      await refreshSession();
    }
    showToast(`Analysis complete: ${resData.analysis.overall_match_score}% match for ${resData.analysis.target_role}`);
  } catch (err) {
    $("analysisLoading").classList.add("hidden");
    $("analysisPlaceholder").classList.remove("hidden");
    errBox.textContent = err.message;
    errBox.classList.remove("hidden");
  }
}

function renderAnalysisResults(analysis) {
  $("analysisLoading").classList.add("hidden");
  $("analysisPlaceholder").classList.add("hidden");
  $("analysisOutput").classList.remove("hidden");

  const score = analysis.overall_match_score;
  const circumference = 314;
  $("resMatchRing").style.strokeDashoffset = String(circumference - (score / 100) * circumference);
  $("resMatchScore").textContent = `${score}%`;
  $("resReadinessLabel").textContent = analysis.readiness_label;
  $("resEngineTag").textContent = analysis.analysis_engine || "Weighted Pandas Engine";

  const companyText = analysis.dream_company ? ` @ ${analysis.dream_company}` : "";
  $("resTitle").textContent = `${analysis.target_role}${companyText}`;
  $("resCompanyNote").textContent =
    analysis.company_note ||
    `Evaluated against ${analysis.scoring_summary.total_required_skills} weighted role competencies.`;

  $("resTechScore").textContent = `${analysis.technical_score}%`;
  $("resSoftScore").textContent = `${analysis.soft_score}%`;
  $("resWeightSummary").textContent = `${analysis.scoring_summary.earned_weight} / ${analysis.scoring_summary.total_weight}`;

  // Counts
  $("countPossessed").textContent = String(analysis.possessed_skills.length);
  $("countImprove").textContent = String(analysis.skills_to_improve.length);
  $("countMissingTech").textContent = String(analysis.missing_technical_skills.length);
  $("countMissingSoft").textContent = String(analysis.missing_soft_skills.length);

  // Lists
  $("listPossessed").innerHTML = analysis.possessed_skills.length
    ? analysis.possessed_skills
        .map(
          (s) => `
          <div class="gap-row">
            <div><strong>${escapeHtml(s.name)}</strong><small>Your level: ${escapeHtml(s.current_level)} (Target: ${escapeHtml(s.target_level)})</small></div>
            <span class="tag tag-emerald">Mastered</span>
          </div>`
        )
        .join("")
    : `<p class="empty-hint">No skills fully mastered yet — keep building!</p>`;

  $("listImprove").innerHTML = analysis.skills_to_improve.length
    ? analysis.skills_to_improve
        .map(
          (s) => `
          <div class="gap-row">
            <div><strong>${escapeHtml(s.name)}</strong><small>${escapeHtml(s.current_level)} → ${escapeHtml(s.target_level)}</small></div>
            <span class="tag tag-amber">Upgrade</span>
          </div>`
        )
        .join("")
    : `<p class="empty-hint">All matching skills meet target proficiency!</p>`;

  $("listMissingTech").innerHTML = analysis.missing_technical_skills.length
    ? analysis.missing_technical_skills
        .map(
          (s) => `
          <div class="gap-row">
            <div><strong>${escapeHtml(s.name)}</strong><small>${escapeHtml(s.tier)} · Target: ${escapeHtml(s.target_level)}</small></div>
            <span class="tag ${priorityBadgeClass(s.priority)}">${escapeHtml(s.priority)}</span>
          </div>`
        )
        .join("")
    : `<p class="empty-hint">Zero missing technical skills!</p>`;

  $("listMissingSoft").innerHTML = analysis.missing_soft_skills.length
    ? analysis.missing_soft_skills
        .map(
          (s) => `
          <div class="gap-row">
            <div><strong>${escapeHtml(s.name)}</strong><small>${escapeHtml(s.tier)} · Target: ${escapeHtml(s.target_level)}</small></div>
            <span class="tag ${priorityBadgeClass(s.priority)}">${escapeHtml(s.priority)}</span>
          </div>`
        )
        .join("")
    : `<p class="empty-hint">Zero missing soft skills!</p>`;

  $("listLearningOrder").innerHTML = analysis.recommended_learning_order.length
    ? analysis.recommended_learning_order
        .map(
          (item) => `
          <li>
            <strong>${escapeHtml(item.skill_name)}</strong>
            <span class="tag ${priorityBadgeClass(item.priority)}">${escapeHtml(item.priority)}</span>
            <span class="muted">(${escapeHtml(item.tier)} • ${escapeHtml(item.gap_type)})</span>
          </li>`
        )
        .join("")
    : `<li>You have satisfied all benchmark skills for this role!</li>`;

  renderSkillChart("analyzerChart", "analyzer", analysis.skill_coverage_chart);
}

function loadSampleAnalysis() {
  $("targetRoleSelect").value = "Data Analyst";
  $("targetRoleInput").classList.add("hidden");
  $("dreamCompanyInput").value = "Amazon";
  state.analyzerSkills = [
    { name: "Python", proficiency: "Intermediate" },
    { name: "SQL", proficiency: "Intermediate" },
    { name: "Excel", proficiency: "Intermediate" },
    { name: "Power BI", proficiency: "Beginner" },
  ];
  renderAddedSkills();
  runSkillGapAnalysis();
}

// ==================== CHARTS ====================
function renderSkillChart(canvasId, chartKey, coverageRows) {
  const canvas = $(canvasId);
  if (!canvas || typeof Chart === "undefined") return;

  if (state.charts[chartKey]) {
    state.charts[chartKey].destroy();
  }

  const topRows = coverageRows.slice(0, 10);
  state.charts[chartKey] = new Chart(canvas, {
    type: "bar",
    data: {
      labels: topRows.map((r) => r.skill),
      datasets: [
        {
          label: "Your Proficiency",
          data: topRows.map((r) => r.user_score),
          backgroundColor: "rgba(182, 255, 92, 0.85)",
          borderRadius: 6,
        },
        {
          label: "Role Benchmark",
          data: topRows.map((r) => r.target_score),
          backgroundColor: "rgba(54, 217, 138, 0.28)",
          borderColor: "rgba(54, 217, 138, 0.7)",
          borderWidth: 1,
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: "#9BA69F", font: { family: "Inter" } } },
      },
      scales: {
        x: {
          ticks: { color: "#9BA69F", font: { size: 11 } },
          grid: { color: "rgba(245, 247, 245, 0.05)" },
        },
        y: {
          beginAtZero: true,
          max: 100,
          ticks: { color: "#9BA69F", callback: (v) => `${v}%` },
          grid: { color: "rgba(245, 247, 245, 0.06)" },
        },
      },
    },
  });
}

function renderBreakdownDoughnut(analysis) {
  const canvas = $("dashBreakdownChart");
  if (!canvas || typeof Chart === "undefined") return;

  if (state.charts.dashBreakdown) {
    state.charts.dashBreakdown.destroy();
  }

  const s = analysis.scoring_summary;
  state.charts.dashBreakdown = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: ["Mastered", "Needs Improvement", "Missing"],
      datasets: [
        {
          data: [s.mastered_count, s.improve_count, s.missing_count],
          backgroundColor: ["#36D98A", "#FFBE4D", "#FF6B6B"],
          borderColor: "#101713",
          borderWidth: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      plugins: {
        legend: { position: "bottom", labels: { color: "#9BA69F", padding: 14 } },
      },
    },
  });
}

// ==================== STUDENT DASHBOARD ====================
async function renderDashboard() {
  const banner = $("dashboardGuestBanner");
  let payload = state.user;

  if (state.authenticated) {
    banner.classList.add("hidden");
    try {
      payload = await apiFetch("/api/dashboard");
      state.user = payload;
      state.latestAnalysis = payload.live_analysis;
    } catch (err) {
      console.error(err);
    }
  } else {
    banner.classList.remove("hidden");
    // Ensure we still have a live analysis to show even in guest mode
    if (!state.latestAnalysis) {
      try {
        const res = await apiFetch("/api/analyze", {
          method: "POST",
          body: JSON.stringify({
            target_role: "Data Analyst",
            dream_company: "Amazon",
            skills: state.analyzerSkills,
          }),
        });
        state.latestAnalysis = res.analysis;
      } catch (err) {
        return;
      }
    }
  }

  const analysis = state.latestAnalysis;
  if (!analysis) return;

  const userName = payload?.user?.name || "Future Talent";
  const goalCompany = analysis.dream_company ? ` @ ${analysis.dream_company}` : "";
  $("dashWelcomeTitle").textContent = `Welcome back, ${userName}`;
  $("dashGoalText").textContent = `${analysis.target_role}${goalCompany}`;
  $("dashRoleBadge").textContent = analysis.target_role;

  // Compute readiness ring
  const score = analysis.overall_match_score;
  const circ = 232.5;
  $("dashReadinessRing").style.strokeDashoffset = String(circ - (score / 100) * circ);
  $("dashReadinessVal").textContent = `${Math.round(score)}%`;
  $("dashReadinessLabel").textContent = analysis.readiness_label;

  $("dashMatchPct").textContent = `${score}%`;
  $("dashMatchNote").textContent = `Tech ${analysis.technical_score}% · Soft ${analysis.soft_score}%`;
  $("dashMasteredCount").textContent = String(analysis.scoring_summary.mastered_count);
  $("dashImproveNote").textContent = `${analysis.scoring_summary.improve_count} improve · ${analysis.scoring_summary.missing_count} missing`;

  // Roadmap completion
  const allSteps = [
    ...analysis.roadmap.Beginner,
    ...analysis.roadmap.Intermediate,
    ...analysis.roadmap.Advanced,
  ];
  const doneCount = allSteps.filter((st) => isStepCompleted(st)).length;
  const roadmapPct = allSteps.length ? Math.round((doneCount / allSteps.length) * 100) : 100;
  $("dashRoadmapPct").textContent = `${roadmapPct}%`;
  $("dashRoadmapBar").style.width = `${roadmapPct}%`;

  renderSkillChart("dashCoverageChart", "dashCoverage", analysis.skill_coverage_chart);
  renderBreakdownDoughnut(analysis);

  $("dashProfileOverview").innerHTML = `
    <div><strong>Level:</strong> ${escapeHtml(payload?.user?.experience_level || "Student / Guest Preview")}</div>
    <div><strong>Tracked Skills:</strong> ${escapeHtml((payload?.skills || state.analyzerSkills).length)} skills indexed</div>
    <div><strong>Benchmark:</strong> ${escapeHtml(analysis.scoring_summary.total_required_skills)} role competencies</div>
  `;

  // Recommended next steps
  const nextSteps = allSteps.filter((st) => !isStepCompleted(st)).slice(0, 4);
  $("dashRecommendedList").innerHTML = nextSteps.length
    ? nextSteps
        .map(
          (st) => `
          <div class="rec-item">
            <div>
              <div class="step-badges mb-3" style="margin-bottom:0.35rem">
                <span class="tag ${priorityBadgeClass(st.priority)}">${escapeHtml(st.priority)}</span>
                <span class="tag tag-neutral">${escapeHtml(st.tier)} · ${escapeHtml(st.estimated_duration)}</span>
              </div>
              <h4>${escapeHtml(st.skill_name)}</h4>
              <p>${escapeHtml(st.why_it_matters)}</p>
            </div>
            <button type="button" class="btn btn-secondary btn-sm" data-goto="roadmap">Start</button>
          </div>`
        )
        .join("")
    : `<p class="muted">All roadmap milestones for this role are completed!</p>`;

  $("dashRecommendedList").querySelectorAll("[data-goto]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.goto));
  });

  // Recent activities
  const activities = payload?.activities || [
    {
      description: `Previewed ${analysis.target_role}${goalCompany} readiness (${score}% match)`,
      created_at: new Date().toISOString(),
    },
    {
      description: "Sign in or click Demo Student to persist milestones in SQLite",
      created_at: new Date().toISOString(),
    },
  ];
  $("dashActivityFeed").innerHTML = activities
    .map(
      (act) => `
      <li>
        <span class="act-dot"></span>
        <div>
          <div>${escapeHtml(act.description)}</div>
          <span class="act-time">${escapeHtml(formatTimeAgo(act.created_at))}</span>
        </div>
      </li>`
    )
    .join("");
}

// ==================== PERSONALIZED LEARNING ROADMAP ====================
function isStepCompleted(step) {
  if (state.authenticated) return Boolean(step.completed);
  return Boolean(step.completed) || state.guestCompletedSkills.has(step.skill_name.toLowerCase());
}

async function renderRoadmap() {
  if (!state.latestAnalysis) {
    try {
      const res = await apiFetch("/api/analyze", {
        method: "POST",
        body: JSON.stringify({
          target_role: state.user?.user?.target_role || "Data Analyst",
          dream_company: state.user?.user?.dream_company || "Amazon",
          skills: state.analyzerSkills,
        }),
      });
      state.latestAnalysis = res.analysis;
    } catch (err) {
      $("roadmapContent").innerHTML = `<div class="glass-card panel-card"><p class="muted">Run an analysis first to generate your roadmap.</p></div>`;
      return;
    }
  }

  const analysis = state.latestAnalysis;
  const companyText = analysis.dream_company ? ` @ ${analysis.dream_company}` : "";
  $("roadmapRoleHeader").textContent = `Tailored 3-tier execution roadmap for ${analysis.target_role}${companyText}`;

  const tiers = ["Beginner", "Intermediate", "Advanced"];
  const allSteps = tiers.flatMap((t) => analysis.roadmap[t] || []);
  const completedCount = allSteps.filter(isStepCompleted).length;
  const pct = allSteps.length ? Math.round((completedCount / allSteps.length) * 100) : 100;

  $("roadmapOverallPct").textContent = `${completedCount}/${allSteps.length} (${pct}%)`;
  $("roadmapOverallBar").style.width = `${pct}%`;

  const search = state.roadmapSearch.trim().toLowerCase();
  const tierFilter = state.roadmapTierFilter;
  const statusFilter = state.roadmapStatusFilter;

  const visibleTiers = tiers.filter((t) => tierFilter === "ALL" || tierFilter === t);

  const html = visibleTiers
    .map((tier) => {
      const steps = (analysis.roadmap[tier] || []).filter((st) => {
        const done = isStepCompleted(st);
        const statusOk =
          statusFilter === "all" ||
          (statusFilter === "completed" && done) ||
          (statusFilter === "pending" && !done);
        const searchOk =
          !search ||
          st.skill_name.toLowerCase().includes(search) ||
          st.why_it_matters.toLowerCase().includes(search) ||
          st.project_suggestion.toLowerCase().includes(search);
        return statusOk && searchOk;
      });

      if (steps.length === 0) return "";

      return `
        <section class="roadmap-tier-section">
          <div class="tier-section-header">
            <div>
              <span class="section-eyebrow">${escapeHtml(tier)} TIER</span>
              <h3>${escapeHtml(tier)} Milestones</h3>
            </div>
            <span class="tag tag-neutral">${steps.length} skill${steps.length > 1 ? "s" : ""}</span>
          </div>
          <div class="roadmap-cards-grid">
            ${steps
              .map((st) => {
                const done = isStepCompleted(st);
                return `
                  <article class="glass-card roadmap-step-card ${done ? "is-completed" : ""}">
                    <div>
                      <div class="step-card-top">
                        <div>
                          <div class="step-badges">
                            <span class="tag ${priorityBadgeClass(st.priority)}">${escapeHtml(st.priority)} Priority</span>
                            <span class="tag tag-neutral">${escapeHtml(st.category)}</span>
                            <span class="tag tag-emerald">${escapeHtml(st.gap_type)}</span>
                          </div>
                          <h3 class="mt-2">${escapeHtml(st.skill_name)}</h3>
                        </div>
                        <span class="mono-muted">⏱ ${escapeHtml(st.estimated_duration)}</span>
                      </div>
                      <p class="step-why">${escapeHtml(st.why_it_matters)}</p>
                    </div>

                    <div class="step-meta-box">
                      <div><strong>Hands-On Project:</strong> <span class="muted">${escapeHtml(st.project_suggestion)}</span></div>
                      <div>
                        <strong>Free Resources:</strong>
                        <div class="resource-links mt-2">
                          ${st.free_resources
                            .map(
                              (res) =>
                                `<a href="${escapeHtml(res.url)}" target="_blank" rel="noopener noreferrer" class="resource-link">${escapeHtml(res.provider)}: ${escapeHtml(res.title)} ↗</a>`
                            )
                            .join("")}
                        </div>
                      </div>
                    </div>

                    <div class="step-card-footer">
                      <span class="muted" style="font-size:0.8rem">Target: <strong>${escapeHtml(st.target_level)}</strong></span>
                      <button type="button" class="btn btn-sm ${done ? "btn-secondary" : "btn-primary"} toggle-milestone-btn"
                        data-skill-name="${escapeHtml(st.skill_name)}"
                        data-tier="${escapeHtml(st.tier)}"
                        data-next-state="${done ? "false" : "true"}">
                        ${done ? "✓ Completed" : "Mark as Completed"}
                      </button>
                    </div>
                  </article>
                `;
              })
              .join("")}
          </div>
        </section>
      `;
    })
    .join("");

  $("roadmapContent").innerHTML =
    html ||
    `<div class="glass-card panel-card"><p class="muted">No roadmap milestones match your current filter.</p></div>`;

  $("roadmapContent").querySelectorAll(".toggle-milestone-btn").forEach((btn) => {
    btn.addEventListener("click", () =>
      toggleRoadmapMilestone(btn.dataset.skillName, btn.dataset.tier, btn.dataset.nextState === "true")
    );
  });
}

async function toggleRoadmapMilestone(skillName, tier, completed) {
  if (state.authenticated) {
    try {
      const payload = await apiFetch("/api/roadmap/toggle", {
        method: "POST",
        body: JSON.stringify({ skill_name: skillName, tier, completed }),
      });
      syncAuthUI(payload);
      renderRoadmap();
      showToast(completed ? `Marked ${skillName} completed! Readiness score updated.` : `Reopened ${skillName}.`);
    } catch (err) {
      showToast(err.message);
    }
  } else {
    if (completed) state.guestCompletedSkills.add(skillName.toLowerCase());
    else state.guestCompletedSkills.delete(skillName.toLowerCase());
    renderRoadmap();
    showToast(
      completed
        ? `Marked ${skillName} completed (Sign in to save permanently).`
        : `Reopened ${skillName}.`
    );
  }
}

// ==================== PROFILE VIEW ====================
function renderProfileView() {
  if (!state.authenticated || !state.user) {
    openAuthModal("login");
    return;
  }
  const u = state.user.user;
  $("profName").value = u.name || "";
  $("profEmail").value = u.email || "";
  $("profTargetRole").value = u.target_role || "Data Analyst";
  $("profDreamCompany").value = u.dream_company || "";
  $("profExperience").value = u.experience_level || "Student / Fresher";
  $("profBio").value = u.bio || "";
  $("profileMessage").classList.add("hidden");

  const hist = state.user.analyses_history || [];
  $("profileHistoryList").innerHTML = hist.length
    ? hist
        .map(
          (h) => `
          <div class="history-item">
            <div>
              <strong>${escapeHtml(h.target_role)}${h.dream_company ? ` @ ${escapeHtml(h.dream_company)}` : ""}</strong>
              <div class="act-time">${escapeHtml(formatTimeAgo(h.created_at))}</div>
            </div>
            <span class="tag tag-lime">${escapeHtml(h.match_score)}% · ${escapeHtml(h.readiness_label)}</span>
          </div>`
        )
        .join("")
    : `<p class="muted">No saved analyses yet. Run your first skill gap analysis!</p>`;
}

async function saveProfile(e) {
  e.preventDefault();
  const msg = $("profileMessage");
  msg.classList.add("hidden");
  try {
    const payload = await apiFetch("/api/profile", {
      method: "PUT",
      body: JSON.stringify({
        name: $("profName").value.trim(),
        target_role: $("profTargetRole").value,
        dream_company: $("profDreamCompany").value.trim(),
        experience_level: $("profExperience").value,
        bio: $("profBio").value.trim(),
      }),
    });
    syncAuthUI(payload);
    msg.textContent = "Profile updated and dashboard metrics recalculated!";
    msg.classList.remove("hidden");
    showToast("Profile saved.");
  } catch (err) {
    showToast(err.message);
  }
}

// ==================== JD SKILL EXTRACTOR (BeautifulSoup) ====================
async function handleExtractJd() {
  const content = $("jdInputText").value.trim();
  if (!content) {
    showToast("Please paste some text first.");
    return;
  }
  try {
    const data = await apiFetch("/api/extract-jd", {
      method: "POST",
      body: JSON.stringify({ content }),
    });
    const found = data.extracted_skills || [];
    if (found.length === 0) {
      showToast("No known technical/soft skills detected in that snippet.");
      return;
    }
    found.forEach((skill) => addSkillToBuilder(skill, "Intermediate"));
    $("jdModal").classList.add("hidden");
    $("jdInputText").value = "";
    showToast(`Extracted & added ${found.length} skill(s): ${found.join(", ")}`);
  } catch (err) {
    showToast(err.message);
  }
}

// ==================== INITIALIZATION & EVENTS ====================
function bindEvents() {
  // Primary nav + scroll links
  document.querySelectorAll("[data-view]").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      switchView(el.dataset.view);
    });
  });

  document.querySelectorAll("[data-scroll]").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      switchView("home", el.dataset.scroll);
    });
  });

  document.querySelectorAll("[data-goto]").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      switchView(el.dataset.goto);
    });
  });

  $("mobileMenuBtn")?.addEventListener("click", () => {
    const drawer = $("mobileDrawer");
    const isHidden = drawer.classList.toggle("hidden");
    $("mobileMenuBtn").setAttribute("aria-expanded", String(!isHidden));
  });

  // Hero preview tabs
  document.querySelectorAll("#heroPreviewTabs .preview-tab").forEach((tab) => {
    tab.addEventListener("click", () => renderHeroPreview(tab.dataset.previewRole));
  });

  $("heroDemoBtn")?.addEventListener("click", loginAsDemoStudent);
  $("dashDemoLoginBtn")?.addEventListener("click", loginAsDemoStudent);
  $("dashOpenLoginBtn")?.addEventListener("click", () => openAuthModal("login"));

  // Auth modal
  $("openLoginBtn")?.addEventListener("click", () => openAuthModal("login"));
  $("openRegisterBtn")?.addEventListener("click", () => openAuthModal("register"));
  $("closeAuthModal")?.addEventListener("click", closeAuthModal);
  $("demoLoginModalBtn")?.addEventListener("click", loginAsDemoStudent);
  $("logoutBtn")?.addEventListener("click", handleLogout);
  $("openProfileBtn")?.addEventListener("click", () => switchView("profile"));

  document.querySelectorAll(".auth-tab").forEach((tab) => {
    tab.addEventListener("click", () => setAuthMode(tab.dataset.authMode));
  });
  $("authForm")?.addEventListener("submit", handleAuthSubmit);

  // Career modal
  $("closeCareerModal")?.addEventListener("click", () => $("careerModal").classList.add("hidden"));
  $("careerModal")?.addEventListener("click", (e) => {
    if (e.target === $("careerModal")) $("careerModal").classList.add("hidden");
  });

  // JD Extractor modal
  $("openJdModalBtn")?.addEventListener("click", () => $("jdModal").classList.remove("hidden"));
  $("closeJdModal")?.addEventListener("click", () => $("jdModal").classList.add("hidden"));
  $("cancelJdBtn")?.addEventListener("click", () => $("jdModal").classList.add("hidden"));
  $("extractJdBtn")?.addEventListener("click", handleExtractJd);

  // Analyzer controls
  $("targetRoleSelect")?.addEventListener("change", (e) => {
    $("targetRoleInput").classList.toggle("hidden", e.target.value !== "__custom__");
  });

  document.querySelectorAll("#companyQuickPills .chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      $("dreamCompanyInput").value = btn.dataset.company;
    });
  });

  document.querySelectorAll("#skillQuickSuggestions .chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      addSkillToBuilder(btn.dataset.skill, $("skillProficiencySelect").value);
    });
  });

  $("addSkillBtn")?.addEventListener("click", () => {
    addSkillToBuilder($("skillNameInput").value, $("skillProficiencySelect").value);
    $("skillNameInput").value = "";
    $("skillNameInput").focus();
  });

  $("skillNameInput")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      $("addSkillBtn").click();
    }
  });

  $("clearSkillsBtn")?.addEventListener("click", () => {
    state.analyzerSkills = [];
    renderAddedSkills();
  });

  $("analyzerForm")?.addEventListener("submit", runSkillGapAnalysis);
  $("loadSampleBtn")?.addEventListener("click", loadSampleAnalysis);
  $("placeholderSampleBtn")?.addEventListener("click", loadSampleAnalysis);

  // Roadmap filters
  document.querySelectorAll("#roadmapTierTabs .filter-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("#roadmapTierTabs .filter-tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      state.roadmapTierFilter = tab.dataset.tier;
      renderRoadmap();
    });
  });

  $("roadmapSearchInput")?.addEventListener("input", (e) => {
    state.roadmapSearch = e.target.value;
    renderRoadmap();
  });

  $("roadmapStatusFilter")?.addEventListener("change", (e) => {
    state.roadmapStatusFilter = e.target.value;
    renderRoadmap();
  });

  // Career filters
  document.querySelectorAll("#careerCategoryTabs .filter-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("#careerCategoryTabs .filter-tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      state.careerCategoryFilter = tab.dataset.category;
      renderCareersGrid();
    });
  });

  $("careerSearchInput")?.addEventListener("input", (e) => {
    state.careerSearch = e.target.value;
    renderCareersGrid();
  });

  // Profile form
  $("profileForm")?.addEventListener("submit", saveProfile);
}

document.addEventListener("DOMContentLoaded", async () => {
  initHeroLightTrails();
  renderHeroPreview("data-analyst");
  renderAddedSkills();
  bindEvents();
  await Promise.all([loadRoles(), refreshSession()]);
});
