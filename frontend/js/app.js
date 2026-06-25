// BridgeWork SPA orchestration: session bootstrap, navigation, and screen renderers.
import { getJSON, postJSON, streamChat } from "/js/api.js";

const STATES = ["saved", "applied", "interview", "offer", "placed"];
let workerId = null;
let currentRole = null; // {role_id, title, provider_ids}

const $ = (id) => document.getElementById(id);

// ---------- session bootstrap (this is what makes memory persist across visits) ----------
async function boot() {
  const stored = localStorage.getItem("bridgework_worker_id");
  const res = await postJSON("/api/session", { worker_id: stored || undefined });
  workerId = res.worker_id;
  localStorage.setItem("bridgework_worker_id", workerId);
  $("session-badge").textContent = res.resumed
    ? `Welcome back · ${workerId}`
    : `New session · ${workerId}`;
  if (res.resumed) {
    addMessage("assistant", "Welcome back — I still have everything from last time. Want to pick up where we left off?");
    refreshSkillsPanel();
  } else {
    addMessage("assistant", "Hi — I'm here to help you find your next role. Tell me about the work you've done. Take your time.");
  }
}

$("start-over").onclick = () => {
  localStorage.removeItem("bridgework_worker_id");
  location.reload();
};

// ---------- navigation ----------
document.querySelectorAll(".tab").forEach((t) => {
  t.onclick = () => show(t.dataset.screen);
});
function show(screen) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.screen === screen));
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  $(`screen-${screen}`).classList.add("active");
  if (screen === "skills") renderSkills();
  if (screen === "roles") renderRoles();
  if (screen === "progress") renderProgress();
}

// ---------- 1. chat ----------
function addMessage(who, text) {
  const wrap = document.createElement("div");
  wrap.className = `msg ${who}`;
  wrap.innerHTML = `<div class="who">${who === "user" ? "You" : "BridgeWork"}</div><div class="bubble"></div>`;
  wrap.querySelector(".bubble").textContent = text;
  $("messages").appendChild(wrap);
  $("messages").scrollTop = $("messages").scrollHeight;
  return wrap.querySelector(".bubble");
}

$("chat-form").onsubmit = async (e) => {
  e.preventDefault();
  const input = $("chat-input");
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  addMessage("user", text);
  const bubble = addMessage("assistant", "");
  $("send-btn").disabled = true;
  let acc = "";
  await streamChat(workerId, text, {
    onDelta: (d) => { acc += d; bubble.textContent = acc; $("messages").scrollTop = $("messages").scrollHeight; },
    onError: (msg) => { bubble.parentElement.innerHTML = `<div class="error">${msg}</div>`; },
    onDone: () => {},
  });
  $("send-btn").disabled = false;
  if (acc) refreshSkillsPanel(); // watch skills appear live
};

// Re-extract skills after a turn and render the live panel.
async function refreshSkillsPanel() {
  $("skills-spin").hidden = false;
  try {
    const profile = await postJSON(`/api/workers/${workerId}/profile/refresh`, {});
    renderLiveSkills(profile.skills);
  } catch (err) {
    $("live-skills").innerHTML = `<p class="muted">${err.message}</p>`;
  } finally {
    $("skills-spin").hidden = true;
  }
}

function renderLiveSkills(skills) {
  if (!skills || !skills.length) {
    $("live-skills").innerHTML = `<p class="muted">Keep going — I'll surface skills as you describe your work.</p>`;
    return;
  }
  $("live-skills").innerHTML = skills
    .sort((a, b) => b.level - a.level)
    .map((s) => `<span class="chip">${s.skill_id} · level ${s.level}/5<small>${s.evidence || ""}</small></span>`)
    .join("");
}

// ---------- 2. skills ----------
async function renderSkills() {
  const p = await getJSON(`/api/workers/${workerId}/profile`);
  $("skills-summary").textContent = p.summary || "Chat in “Tell your story”, then I'll extract your transferable skills here.";
  $("skills-grid").innerHTML = (p.skills || [])
    .sort((a, b) => b.level - a.level)
    .map((s) => `<div class="card"><h4>${s.skill_id}</h4><div class="level">Level ${s.level} / 5</div><div class="evidence">${s.evidence || ""}</div></div>`)
    .join("") || `<p class="muted">No skills yet.</p>`;
}

// ---------- 3. roles ----------
async function renderRoles() {
  const data = await getJSON(`/api/workers/${workerId}/dashboard`);
  if (!data.has_profile) {
    $("roles-list").innerHTML = `<p class="muted">Tell your story first, then update your skills — your matched roles will appear here.</p>`;
    return;
  }
  $("roles-list").innerHTML = data.matches.map((m) => {
    const have = m.matched_skills.map((s) => `<span class="tag">${s.label}</span>`).join("");
    const gap = m.missing_skills.map((g) => `<span class="tag gap">${g.label}</span>`).join("") || `<span class="tag">no real gap</span>`;
    const note = m.adjacency_note ? `<p class="note">${m.adjacency_note}</p>` : "";
    return `<div class="role-card">
      <div class="role-head">
        <div><h3>${m.title}</h3><span class="sector">${m.sector.replace(/_/g, " ")}</span></div>
        <div class="match">${m.match_percent}%</div>
      </div>
      ${note}
      <div class="why"><strong>Why this fits you:</strong><br>${have}</div>
      <div class="why"><strong>What's missing:</strong><br>${gap}</div>
      <button class="btn" data-role="${m.role_id}" data-title="${m.title}">See your plan →</button>
    </div>`;
  }).join("");
  $("roles-list").querySelectorAll("button[data-role]").forEach((b) => {
    b.onclick = () => { renderPlan(b.dataset.role, b.dataset.title); show("plan"); };
  });
}

// ---------- 4. plan (skill gap + bridge) ----------
async function renderPlan(roleId, title) {
  $("plan-title").textContent = `Your plan — ${title}`;
  $("plan-body").innerHTML = `<p class="muted">Building your bridge…</p>`;
  const plan = await getJSON(`/api/workers/${workerId}/roles/${roleId}/bridge`);
  currentRole = { role_id: roleId, title, provider_ids: [...new Set(plan.modules.map((m) => m.provider_id))] };

  const modules = plan.modules.map((m) => `
    <div class="module">
      <strong>${m.order}. ${m.title}</strong>
      <div class="meta">${m.provider_name} · ${m.duration_weeks} weeks · £${m.cost.amount} · ${m.delivery.replace(/_/g, " ")}</div>
      <div class="outcome-stat">${m.provider_outcome_score}% of graduates placed within 6 months</div>
      <div>Closes: ${m.closes_skills.map((s) => s.label).join(", ")}</div>
    </div>`).join("");

  const followon = plan.optional_followon.length
    ? `<div class="plan-block"><h3>Optional follow-on</h3>${plan.optional_followon.map((m) => `<div class="module"><strong>${m.title}</strong><div class="meta">${m.provider_name} · ${m.duration_weeks} weeks</div></div>`).join("")}</div>`
    : "";

  $("plan-body").innerHTML = `
    <div class="plan-block bridge">
      <h3>Your bridge — about ${Math.round(plan.total_duration_weeks / 4.3)} months (${plan.total_duration_weeks} weeks)</h3>
      ${plan.why_this_bridge ? `<p class="rationale">${plan.why_this_bridge}</p>` : ""}
      ${modules || `<p class="muted">You already meet this role — no bridge needed.</p>`}
      <p class="meta">Total: ${plan.total_duration_weeks} weeks · £${plan.total_cost.amount} · role readiness ${Math.round(plan.coverage_before * 100)}% → ${Math.round(plan.coverage_after * 100)}%</p>
      <button class="btn" id="start-plan">Start this plan →</button>
    </div>
    ${followon}`;

  $("start-plan").onclick = async () => {
    await postJSON("/api/outcomes", { worker_id: workerId, role_id: roleId, state: "saved", provider_ids: currentRole.provider_ids });
    show("progress");
  };
}

// ---------- 5. progress (outcome tracker) ----------
async function renderProgress() {
  const events = await getJSON(`/api/workers/${workerId}/outcomes`);
  if (!currentRole && events.length) {
    currentRole = { role_id: events[events.length - 1].role_id, title: events[events.length - 1].role_id, provider_ids: events[events.length - 1].provider_ids };
  }
  if (!currentRole) {
    $("progress-body").innerHTML = `<p class="muted">Pick a role and start a plan to track your progress here.</p>`;
    return;
  }
  const reached = new Set(events.filter((e) => e.role_id === currentRole.role_id).map((e) => e.state));
  const buttons = STATES.map((s) => `<button class="stage-btn ${reached.has(s) ? "reached" : ""}" data-state="${s}">${label(s)}</button>`).join("");
  const list = events.slice().reverse().map((e) => `<div class="event">${label(e.state)} — ${e.role_id}${e.salary_offered ? ` · £${e.salary_offered.toLocaleString()}` : ""}</div>`).join("");
  $("progress-body").innerHTML = `
    <p>Tracking: <strong>${currentRole.title}</strong></p>
    <div class="timeline">${buttons}</div>
    <p class="muted">Marking “Placed” feeds back into our provider recommendations — better-performing providers rise for the next worker.</p>
    <div class="events">${list}</div>`;
  $("progress-body").querySelectorAll(".stage-btn").forEach((b) => {
    b.onclick = async () => {
      const state = b.dataset.state;
      let salary = null;
      if (state === "placed") {
        const v = prompt("Congratulations! What salary were you offered (£)?", "42000");
        salary = v ? parseInt(v.replace(/[^0-9]/g, ""), 10) : null;
      }
      await postJSON("/api/outcomes", { worker_id: workerId, role_id: currentRole.role_id, state, salary_offered: salary, provider_ids: currentRole.provider_ids });
      renderProgress();
    };
  });
}

function label(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

boot();
