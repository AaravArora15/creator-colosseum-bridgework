// BridgeWork SPA orchestration: session bootstrap, navigation, and screen renderers.
import { getJSON, postJSON, delJSON, streamChat } from "/js/api.js";

const STATES = ["saved", "applied", "interview", "offer", "placed"];
let workerId = null;
let account = { name: "", email: "", location: "", created_at: "" };
let currentRole = null; // {role_id, title, provider_ids}

const $ = (id) => document.getElementById(id);
const meter = (lvl) =>
  `<div class="meter">${[1, 2, 3, 4, 5].map((n) => `<i class="${n <= lvl ? "on" : ""}"></i>`).join("")}</div>`;
// Readable skill name: prefer the taxonomy label; otherwise humanize a raw
// skill_id like "ops.process_optimization" → "Process optimization".
const skillName = (s) => {
  if (s.label && !s.label.includes(".") && !s.label.includes("_")) return s.label;
  const tail = (s.skill_id || s.label || "").split(".").pop().replace(/_/g, " ").trim();
  return tail ? tail.charAt(0).toUpperCase() + tail.slice(1) : (s.label || s.skill_id);
};
// Readable role title: prefer the real title we've seen; otherwise humanize a raw
// role_id like "role.green.energy_data_analyst" → "Energy Data Analyst".
const roleTitles = {};
const prettyRole = (roleId) => {
  if (roleTitles[roleId]) return roleTitles[roleId];
  const tail = (roleId || "").split(".").pop().replace(/_/g, " ").trim();
  return tail ? tail.replace(/\b\w/g, (c) => c.toUpperCase()) : roleId;
};
const initials = (name) => {
  if (!name || !name.trim()) return "·";
  const p = name.trim().split(/\s+/);
  return (p[0][0] + (p[1] ? p[1][0] : "")).toUpperCase();
};

function setAccountChip() {
  const name = account.name || "Guest";
  $("account-name").textContent = name;
  $("avatar").textContent = initials(account.name);
}

// ---------- session bootstrap (this is what makes memory persist across visits) ----------
async function boot() {
  if (localStorage.getItem("bw_largetext") === "1") document.body.classList.add("large-text");

  const stored = localStorage.getItem("bridgework_worker_id");
  const res = await postJSON("/api/session", { worker_id: stored || undefined });
  workerId = res.worker_id;
  localStorage.setItem("bridgework_worker_id", workerId);
  account = await getJSON(`/api/workers/${workerId}/account`);
  setAccountChip();

  // Only skip the chooser when there's real prior work to resume; a brand-new or
  // empty (resumed-but-no-profile) session always lands on the options.
  if (res.resumed && res.has_profile) {
    startThread({ greeting: `Welcome back${account.name ? ", " + account.name.split(" ")[0] : ""} — I still have everything from last time. Want to pick up where we left off?` });
    refreshSkillsPanel();
  } else {
    showChooser();
  }
}

// ---------- story start: pick a demo worker or tell your own ----------
function showChooser() {
  $("story-start").hidden = false;
  $("chat-thread").hidden = true;
  loadPersonas();
}

function startThread({ greeting, guide = false } = {}) {
  $("story-start").hidden = true;
  $("chat-thread").hidden = false;
  $("story-guide").hidden = !guide;
  if (greeting) addMessage("assistant", greeting);
}

async function loadPersonas() {
  const host = $("persona-cards");
  try {
    const people = await getJSON("/api/personas");
    host.innerHTML = people
      .map(
        (p, i) => `
      <button class="persona-card" data-i="${i}">
        <div class="persona-top">
          <span class="persona-avatar">${initials(p.name)}</span>
          <div class="persona-id">
            <strong>${p.name}<span class="persona-age">, ${p.age}</span></strong>
            <span class="persona-role">${p.former_role}</span>
          </div>
        </div>
        <span class="persona-sector">${p.sector_label}</span>
        <p class="persona-head">${p.headline}</p>
        <p class="persona-blurb">${p.blurb}</p>
        <span class="persona-go">Walk through ${p.name.split(" ")[0]}'s path →</span>
      </button>`
      )
      .join("");
    host.querySelectorAll("button[data-i]").forEach((b) => {
      b.onclick = () => pickPersona(people[Number(b.dataset.i)]);
    });
  } catch (err) {
    host.innerHTML = `<p class="muted">Couldn't load demo workers (${err.message}). You can still tell your own story below.</p>`;
  }
}

function pickPersona(p) {
  startThread({ greeting: `Stepping into ${p.name.split(" ")[0]}'s shoes — here's the story BridgeWork hears.` });
  submitMessage(p.story);
}

$("pick-own").onclick = () => {
  startThread({
    greeting: "Tell me about the work you've done — take your time. The checklist by the box shows what's useful to include.",
    guide: true,
  });
  $("chat-input").focus();
};

// ---------- navigation ----------
document.querySelectorAll(".tab").forEach((t) => (t.onclick = () => show(t.dataset.screen)));
$("account-chip").onclick = () => show("profile");

function show(screen) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.screen === screen));
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  $(`screen-${screen}`).classList.add("active");
  if (screen === "skills") renderSkills();
  if (screen === "roles") renderRoles();
  if (screen === "progress") renderProgress();
  if (screen === "profile") renderProfile();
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

// Shared by the composer and the demo-persona picker, so a demo worker walks the
// exact same live path a real worker does (no faked transcripts).
async function submitMessage(text) {
  text = (text || "").trim();
  if (!text) return;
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
}

$("chat-form").onsubmit = (e) => {
  e.preventDefault();
  const input = $("chat-input");
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  submitMessage(text);
};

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
    .map((s) => `<span class="chip">${skillName(s)} · level ${s.level}/5<small>${s.evidence || ""}</small></span>`)
    .join("");
}

// ---------- 2. skills ----------
async function renderSkills() {
  const p = await getJSON(`/api/workers/${workerId}/profile`);
  $("skills-summary").textContent = p.summary || "Chat in “Tell your story”, then I'll extract your transferable skills here.";
  $("skills-grid").innerHTML =
    (p.skills || [])
      .sort((a, b) => b.level - a.level)
      .map((s) => `<div class="card"><h4>${skillName(s)}</h4><div class="level">Level ${s.level} / 5</div>${meter(s.level)}<div class="evidence">${s.evidence || ""}</div></div>`)
      .join("") || `<p class="muted">No skills yet.</p>`;
}

// ---------- 3. roles ----------
async function renderRoles() {
  const data = await getJSON(`/api/workers/${workerId}/dashboard`);
  if (!data.has_profile) {
    $("roles-list").innerHTML = `<p class="muted">Tell your story first, then update your skills — your matched roles will appear here.</p>`;
    return;
  }
  data.matches.forEach((m) => { roleTitles[m.role_id] = m.title; });
  $("roles-list").innerHTML = data.matches
    .map((m) => {
      const have = m.matched_skills.map((s) => `<span class="tag">${s.label}</span>`).join("");
      const gap = m.missing_skills.map((g) => `<span class="tag gap">${g.label}</span>`).join("") || `<span class="tag">no real gap</span>`;
      const note = m.adjacency_note ? `<p class="note">${m.adjacency_note}</p>` : "";
      return `<div class="role-card">
        <div class="role-head">
          <div><h3>${m.title}</h3><span class="sector">${m.sector.replace(/_/g, " ")}</span></div>
          <div class="match"><div class="ring" style="--p:${m.match_percent}"><span class="num">${m.match_percent}<i>%</i></span></div><span class="lbl">match</span></div>
        </div>
        ${note}
        <div class="why"><strong>Why this fits you:</strong><br>${have}</div>
        <div class="why"><strong>What's missing:</strong><br>${gap}</div>
        <button class="btn" data-role="${m.role_id}" data-title="${m.title}">See your plan →</button>
      </div>`;
    })
    .join("");
  $("roles-list").querySelectorAll("button[data-role]").forEach((b) => {
    b.onclick = () => { renderPlan(b.dataset.role, b.dataset.title); show("plan"); };
  });
}

// ---------- 4. plan (skill gap + bridge) ----------
async function renderPlan(roleId, title) {
  roleTitles[roleId] = title;
  $("plan-title").textContent = `Your plan — ${title}`;
  $("plan-body").innerHTML = `<p class="muted">Building your bridge…</p>`;
  const plan = await getJSON(`/api/workers/${workerId}/roles/${roleId}/bridge`);
  currentRole = { role_id: roleId, title, provider_ids: [...new Set(plan.modules.map((m) => m.provider_id))] };

  const modules = plan.modules
    .map((m) => `
      <div class="module">
        <strong>${m.order}. ${m.title}</strong>
        <div class="meta">${m.provider_name} · ${m.duration_weeks} weeks · £${m.cost.amount} · ${m.delivery.replace(/_/g, " ")}</div>
        <div class="outcome-stat">${m.provider_outcome_score}% of graduates placed within 6 months</div>
        <div class="teaches">Teaches: ${m.closes_skills.map((s) => s.label).join(", ")}</div>
      </div>`)
    .join("");

  const followon = plan.optional_followon.length
    ? `<div class="plan-block"><h3>Optional follow-on</h3>${plan.optional_followon.map((m) => `<div class="module"><strong>${m.title}</strong><div class="meta">${m.provider_name} · ${m.duration_weeks} weeks</div></div>`).join("")}</div>`
    : "";

  $("plan-body").innerHTML = `
    <div class="plan-block bridge">
      <h3>Your bridge — about ${Math.max(1, Math.round(plan.total_duration_weeks / 4.3))} months (${plan.total_duration_weeks} weeks)</h3>
      ${plan.why_this_bridge ? `<p class="rationale">${plan.why_this_bridge}</p>` : ""}
      ${modules || `<p class="muted">You already meet this role — no bridge needed.</p>`}
      <p class="readiness">Total: ${plan.total_duration_weeks} weeks · £${plan.total_cost.amount} · role readiness ${Math.round(plan.coverage_before * 100)}% → ${Math.round(plan.coverage_after * 100)}%</p>
      <button class="btn" id="start-plan">Start this plan →</button>
    </div>
    ${followon}`;

  $("start-plan").onclick = async () => {
    await postJSON("/api/outcomes", { worker_id: workerId, role_id: roleId, state: "saved", provider_ids: currentRole.provider_ids });
    show("progress");
  };
}

// ---------- 5. progress (outcome tracker, now with toggle) ----------
async function renderProgress() {
  const events = await getJSON(`/api/workers/${workerId}/outcomes`);
  if (!currentRole && events.length) {
    const last = events[events.length - 1];
    currentRole = { role_id: last.role_id, title: prettyRole(last.role_id), provider_ids: last.provider_ids };
  }
  if (!currentRole) {
    $("progress-body").innerHTML = `<p class="muted">Pick a role and start a plan to track your progress here.</p>`;
    return;
  }
  const mine = events.filter((e) => e.role_id === currentRole.role_id);
  const reached = new Set(mine.map((e) => e.state));
  const buttons = STATES.map((s) => `<button class="stage-btn ${reached.has(s) ? "reached" : ""}" data-state="${s}">${label(s)}</button>`).join("");
  const list = events
    .slice()
    .reverse()
    .map((e) => `<div class="event">${label(e.state)} — ${prettyRole(e.role_id)}${e.salary_offered ? ` · £${e.salary_offered.toLocaleString()}` : ""}</div>`)
    .join("");
  $("progress-body").innerHTML = `
    <p>Tracking: <strong>${currentRole.title}</strong></p>
    <div class="timeline">${buttons}</div>
    <p class="muted small">Marking “Placed” feeds back into our provider recommendations — better-performing providers rise for the next worker. Tap a marked stage again to undo it.</p>
    <div class="events">${list}</div>`;

  $("progress-body").querySelectorAll(".stage-btn").forEach((b) => {
    b.onclick = async () => {
      const state = b.dataset.state;
      if (b.classList.contains("reached")) {
        // toggle OFF
        await delJSON(`/api/outcomes?worker_id=${workerId}&role_id=${encodeURIComponent(currentRole.role_id)}&state=${state}`);
      } else {
        let salary = null;
        if (state === "placed") {
          const v = prompt("Congratulations! What salary were you offered (£)?", "42000");
          salary = v ? parseInt(v.replace(/[^0-9]/g, ""), 10) : null;
        }
        await postJSON("/api/outcomes", { worker_id: workerId, role_id: currentRole.role_id, state, salary_offered: salary, provider_ids: currentRole.provider_ids });
      }
      renderProgress();
    };
  });
}

// ---------- profile ----------
async function renderProfile() {
  account = await getJSON(`/api/workers/${workerId}/account`);
  const profile = await getJSON(`/api/workers/${workerId}/profile`);
  const outcomes = await getJSON(`/api/workers/${workerId}/outcomes`);

  $("profile-avatar").textContent = initials(account.name);
  $("profile-name").textContent = account.name || "Your profile";
  $("profile-sub").textContent = [account.email, account.location].filter(Boolean).join(" · ") || "Add your details below.";

  $("f-name").value = account.name || "";
  $("f-email").value = account.email || "";
  $("f-location").value = account.location || "";
  $("m-id").textContent = account.worker_id;
  $("m-since").textContent = account.created_at ? new Date(account.created_at).toLocaleDateString() : "—";

  const distinctRoles = new Set(outcomes.map((e) => e.role_id)).size;
  const interviews = new Set(outcomes.filter((e) => e.state === "interview").map((e) => e.role_id)).size;
  const placed = outcomes.filter((e) => e.state === "placed").length;
  $("journey-stats").innerHTML = [
    ["Skills found", (profile.skills || []).length],
    ["Roles tracked", distinctRoles],
    ["Interviews", interviews],
    ["Placements", placed],
  ].map(([k, v]) => `<div class="stat"><div class="v">${v}</div><div class="k">${k}</div></div>`).join("");

  // settings (browser-local)
  $("s-largetext").checked = localStorage.getItem("bw_largetext") === "1";
  $("s-notify").checked = localStorage.getItem("bw_notify") === "1";

  $("save-account").onclick = async () => {
    const body = { name: $("f-name").value.trim(), email: $("f-email").value.trim(), location: $("f-location").value.trim() };
    account = await postJSON(`/api/workers/${workerId}/account`, body);
    setAccountChip();
    $("profile-name").textContent = account.name || "Your profile";
    $("profile-avatar").textContent = initials(account.name);
    $("save-status").textContent = "Saved.";
    setTimeout(() => ($("save-status").textContent = ""), 2500);
  };
  $("s-largetext").onchange = (e) => {
    localStorage.setItem("bw_largetext", e.target.checked ? "1" : "0");
    document.body.classList.toggle("large-text", e.target.checked);
  };
  $("s-notify").onchange = (e) => localStorage.setItem("bw_notify", e.target.checked ? "1" : "0");
  $("change-pw").onclick = () => alert("Password sign-in is coming soon — for now your work is saved to this browser via your Account ID.");
  $("signout").onclick = () => {
    if (confirm("Start fresh? This forgets this browser's session and begins a new worker.")) {
      localStorage.removeItem("bridgework_worker_id");
      location.reload();
    }
  };
}

function label(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

boot();
