/**
 * GestureDeck AI — Dashboard JavaScript v3
 * Handles WebSocket, realtime UI, gesture config, profiles, combos, and settings.
 */

// ─── Constants ─────────────────────────────────────────────────────────────
const GESTURE_EMOJIS = {
    NONE: "🖐️", PEACE: "✌️", THUMBS_UP: "👍", ONE_FINGER: "☝️",
    WAVE: "👋", FIST: "✊", ROCK: "🤟", CALL_ME: "🤙",
    SWIPE_LEFT: "👈", SWIPE_RIGHT: "👉", SWIPE_UP: "👆", SWIPE_DOWN: "👇",
    CIRCLE: "⭕", PINCH_IN: "🤏", PINCH_OUT: "🖐️",
    FACE_SMILE: "😊", FACE_BLINK: "😑", FACE_MOUTH_OPEN: "😮",
    FACE_WINK_LEFT: "😉", FACE_WINK_RIGHT: "😉", FACE_EYEBROW_RAISE: "🤨",
};

const ACTION_TYPE_LABELS = {
    obs: "OBS", macro: "Macro", soundboard: "Sound", system: "System", disabled: "OFF",
};

// ─── State ─────────────────────────────────────────────────────────────────
let ws = null;
let reconnectAttempts = 0;
const MAX_RECONNECT = 10;
let previousLogs = [];
let gestureConfig = {};
let actionCatalog = {};

// ─── DOM ───────────────────────────────────────────────────────────────────
const dom = {
    statusBadge: document.getElementById("status-badge"),
    statusText: document.getElementById("status-text"),
    fpsBadge: document.getElementById("fps-badge"),
    gestureIndicator: document.getElementById("gesture-indicator"),
    gestureEmoji: document.getElementById("gesture-emoji"),
    gestureName: document.getElementById("gesture-name"),
    actionEmoji: document.getElementById("action-emoji"),
    currentGestureName: document.getElementById("current-gesture-name"),
    confidenceBar: document.getElementById("confidence-bar"),
    confidenceValue: document.getElementById("confidence-value"),
    actionTriggered: document.getElementById("action-triggered"),
    lastActionName: document.getElementById("last-action-name"),
    logsContainer: document.getElementById("logs-container"),
    logEmpty: document.getElementById("log-empty"),
    footerFps: document.getElementById("footer-fps"),
    footerCam: document.getElementById("footer-cam"),
    footerGestures: document.getElementById("footer-gestures"),
    footerProfile: document.getElementById("footer-profile"),
    gestureMap: document.getElementById("gesture-map"),
    configList: document.getElementById("config-list"),
    configLoading: document.getElementById("config-loading"),
    disabledCount: document.getElementById("disabled-count"),
    toastContainer: document.getElementById("toast-container"),
    profileBadge: document.getElementById("profile-badge"),
};

const fingerElements = {
    thumb: document.getElementById("finger-thumb"),
    index: document.getElementById("finger-index"),
    middle: document.getElementById("finger-middle"),
    ring: document.getElementById("finger-ring"),
    pinky: document.getElementById("finger-pinky"),
};

// ─── Tab Switching ──────────────────────────────────────────────────────────
function switchTab(tab) {
    document.querySelectorAll(".tab-content").forEach(el => el.classList.add("tab-content--hidden"));
    document.querySelectorAll(".tab-btn").forEach(el => el.classList.remove("tab-btn--active"));
    document.getElementById(`tab-content-${tab}`).classList.remove("tab-content--hidden");
    document.getElementById(`tab-${tab}`).classList.add("tab-btn--active");

    if (tab === "config") loadConfigPanel();
    if (tab === "profiles") loadProfilesPanel();
    if (tab === "settings") loadSettings();
}

// ─── Toast ──────────────────────────────────────────────────────────────────
function showToast(message, type = "info", duration = 3000) {
    const icons = { success: "✓", error: "✕", info: "ℹ" };
    const toast = document.createElement("div");
    toast.className = `toast toast--${type}`;
    toast.innerHTML = `<span>${icons[type]}</span><span>${message}</span>`;
    dom.toastContainer.appendChild(toast);
    setTimeout(() => { toast.classList.add("removing"); setTimeout(() => toast.remove(), 260); }, duration);
}

// ─── WebSocket ──────────────────────────────────────────────────────────────
function connectWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${protocol}//${window.location.host}/ws`);

    ws.onopen = () => {
        reconnectAttempts = 0;
        dom.statusBadge.classList.add("connected");
        dom.statusText.textContent = "Connected";
        dom.footerCam.textContent = "Active";
        dom.footerCam.className = "text-success";
    };

    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.type === "status") updateDashboard(data);
        } catch (e) { console.error("[WS] Parse error:", e); }
    };

    ws.onclose = () => {
        dom.statusBadge.classList.remove("connected");
        dom.statusText.textContent = "Disconnected";
        dom.footerCam.textContent = "Offline";
        dom.footerCam.className = "text-danger";
        if (reconnectAttempts < MAX_RECONNECT) {
            reconnectAttempts++;
            setTimeout(connectWebSocket, Math.min(1000 * reconnectAttempts, 5000));
        }
    };

    ws.onerror = (e) => console.error("[WS] Error:", e);
}

// ─── Dashboard Update ──────────────────────────────────────────────────────
function updateDashboard(data) {
    const gesture = data.gesture || "NONE";
    const dynamicGesture = data.dynamic_gesture || "NONE";
    const expression = data.expression || "NONE";
    const confidence = data.confidence || 0;
    const fps = data.fps || 0;
    const fingerStates = data.finger_states || {};
    const logs = data.logs || [];
    const activeProfile = data.active_profile || "default";

    dom.fpsBadge.textContent = `${fps} FPS`;
    dom.footerFps.textContent = fps;
    if (dom.footerProfile) dom.footerProfile.textContent = activeProfile;
    if (dom.profileBadge) dom.profileBadge.textContent = activeProfile;

    // Determine display gesture (prioritize dynamic > static)
    let displayGesture = gesture;
    if (dynamicGesture !== "NONE") displayGesture = dynamicGesture;

    const emoji = GESTURE_EMOJIS[displayGesture] || "🖐️";
    dom.gestureEmoji.textContent = emoji;
    dom.gestureName.textContent = displayGesture === "NONE" ? "Waiting..." : displayGesture;
    dom.gestureIndicator.classList.toggle("active", displayGesture !== "NONE");

    dom.actionEmoji.textContent = emoji;
    dom.currentGestureName.textContent = displayGesture;
    dom.currentGestureName.classList.toggle("active", displayGesture !== "NONE");

    const confPercent = Math.round(confidence * 100);
    dom.confidenceBar.style.width = `${confPercent}%`;
    dom.confidenceValue.textContent = `${confPercent}%`;

    for (const [finger, el] of Object.entries(fingerElements)) {
        if (el) el.classList.toggle("up", !!fingerStates[finger]);
    }

    // Highlight gesture card
    document.querySelectorAll(".gesture-card").forEach(card => {
        card.classList.toggle("active", card.dataset.gesture === displayGesture && displayGesture !== "NONE");
    });

    updateLogs(logs);

    if (logs.length > 0 && JSON.stringify(logs[0]) !== JSON.stringify(previousLogs[0])) {
        const latest = logs[0];
        dom.lastActionName.textContent = `${GESTURE_EMOJIS[latest.gesture] || "⚡"} ${latest.action}`;
        dom.actionTriggered.classList.add("flash");
        setTimeout(() => dom.actionTriggered.classList.remove("flash"), 800);
    }
    previousLogs = logs;
}

// ─── Gesture Map ────────────────────────────────────────────────────────────
function renderGestureMap(config) {
    if (!dom.gestureMap) return;
    let html = "";
    for (const [key, g] of Object.entries(config)) {
        if (!g.enabled) continue; // Only show enabled in mini map
        const emoji = g.emoji || GESTURE_EMOJIS[key] || "❓";
        const typeLabel = ACTION_TYPE_LABELS[g.action_type] || g.action_type;
        html += `<div class="gesture-card" data-gesture="${key}">
            <span class="gesture-card__emoji">${emoji}</span>
            <div class="gesture-card__info">
                <span class="gesture-card__name">${g.label || key}</span>
                <span class="gesture-card__action">${typeLabel} · ${g.action}</span>
            </div>
        </div>`;
    }
    dom.gestureMap.innerHTML = html;

    const disabledCount = Object.values(config).filter(g => !g.enabled).length;
    if (dom.disabledCount) dom.disabledCount.textContent = disabledCount > 0 ? disabledCount : "";
    const enabledCount = Object.values(config).filter(g => g.enabled).length;
    if (dom.footerGestures) dom.footerGestures.textContent = `${enabledCount}/${Object.keys(config).length} active`;
}

// ─── Config Panel ───────────────────────────────────────────────────────────
async function loadConfigPanel() {
    if (dom.configLoading) dom.configLoading.style.display = "flex";
    try {
        const [gesturesRes, catalogRes] = await Promise.all([fetch("/api/gestures"), fetch("/api/action-types")]);
        gestureConfig = await gesturesRes.json();
        actionCatalog = await catalogRes.json();
        renderConfigPanel(gestureConfig, actionCatalog);
        renderGestureMap(gestureConfig);
    } catch (err) {
        showToast("Failed to load config", "error");
    } finally {
        if (dom.configLoading) dom.configLoading.style.display = "none";
    }
}

function renderConfigPanel(config, catalog) {
    let html = "";
    for (const [key, g] of Object.entries(config)) {
        const emoji = g.emoji || GESTURE_EMOJIS[key] || "❓";
        const isEnabled = g.enabled !== false;
        const typeBadgeClass = `config-type-badge--${isEnabled ? (g.action_type || "macro") : "disabled"}`;
        const typeLabel = isEnabled ? (ACTION_TYPE_LABELS[g.action_type] || g.action_type) : "Disabled";

        let typeOptions = "";
        for (const [typeKey, typeVal] of Object.entries(catalog)) {
            typeOptions += `<option value="${typeKey}" ${g.action_type === typeKey ? "selected" : ""}>${typeVal.label}</option>`;
        }

        const currentTypeActions = catalog[g.action_type]?.actions || {};
        let actionOptions = buildActionOptions(currentTypeActions, g.action);
        const currentActionDef = currentTypeActions[g.action] || {};
        const paramFields = buildParamFields(key, currentActionDef.params || {}, g.params || {});

        html += `<div class="config-item ${isEnabled ? "" : "config-item--disabled"}" id="config-item-${key}" data-gesture="${key}">
            <div class="config-item__header" onclick="toggleExpand('${key}')">
                <span class="config-item__emoji">${emoji}</span>
                <div class="config-item__info">
                    <div class="config-item__name">${g.label || key}</div>
                    <div class="config-item__desc">${g.description || "No description"}</div>
                    <div class="config-item__badges">
                        <span class="config-type-badge ${typeBadgeClass}">${typeLabel}</span>
                        ${isEnabled ? `<span class="config-type-badge" style="background:rgba(255,255,255,.05);color:var(--text-muted);border:1px solid var(--bg-glass-border)">${g.action}</span>` : ""}
                    </div>
                </div>
                <div class="config-item__controls">
                    <label class="toggle-switch" onclick="event.stopPropagation()">
                        <input type="checkbox" id="toggle-${key}" ${isEnabled ? "checked" : ""} onchange="onToggle('${key}', this)">
                        <span class="toggle-track"></span>
                    </label>
                    <span class="config-item__expand"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg></span>
                </div>
            </div>
            <div class="config-item__body">
                <form class="config-form" id="form-${key}" onsubmit="return false">
                    <div class="config-form__row">
                        <div class="config-field"><label>Action Type</label><select class="config-select" id="type-${key}" onchange="onTypeChange('${key}', this.value)">${typeOptions}</select></div>
                        <div class="config-field" id="action-field-${key}"><label>Action</label><select class="config-select" id="action-${key}" onchange="onActionChange('${key}', this.value)">${actionOptions}</select></div>
                    </div>
                    <div id="params-${key}">${paramFields}</div>
                    <div class="config-form__row">
                        <div class="config-field"><label>Description</label><input class="config-input" id="desc-${key}" type="text" value="${g.description || ""}" placeholder="Description"></div>
                        <div class="config-field"><label>Cooldown (ms)</label><input class="config-input" id="cooldown-${key}" type="number" min="100" max="10000" step="100" value="${g.cooldown_ms || 1500}"></div>
                    </div>
                    <div class="config-form__actions">
                        <span class="config-save-status" id="save-status-${key}">✓ Saved</span>
                        <button class="btn btn--primary" onclick="saveGesture('${key}')">Save</button>
                    </div>
                </form>
            </div>
        </div>`;
    }
    if (dom.configList) dom.configList.innerHTML = html;
}

function buildActionOptions(actions, selectedAction) {
    if (!actions || Object.keys(actions).length === 0) return `<option value="">— No actions —</option>`;
    return Object.entries(actions).map(([k, v]) => `<option value="${k}" ${selectedAction === k ? "selected" : ""}>${v.label}</option>`).join("");
}

function buildParamFields(gestureKey, paramDefs, currentValues) {
    if (!paramDefs || Object.keys(paramDefs).length === 0) return "";
    let html = `<div class="config-form__row">`;
    for (const [paramKey, paramDef] of Object.entries(paramDefs)) {
        const val = currentValues[paramKey] ?? paramDef.default ?? "";
        html += `<div class="config-field"><label>${paramDef.label || paramKey}</label><input class="config-input" id="param-${gestureKey}-${paramKey}" type="${paramDef.type || "text"}" data-param="${paramKey}" value="${val}" placeholder="${paramDef.default || ""}"></div>`;
    }
    return html + `</div>`;
}

// ─── Config Interactions ────────────────────────────────────────────────────
function toggleExpand(key) {
    const item = document.getElementById(`config-item-${key}`);
    if (item) item.classList.toggle("expanded");
}

async function onToggle(key, checkbox) {
    const enabled = checkbox.checked;
    try {
        const res = await fetch(`/api/gestures/${key}/toggle`, { method: "POST" });
        const data = await res.json();
        if (data.success) {
            gestureConfig[key].enabled = data.enabled;
            const item = document.getElementById(`config-item-${key}`);
            if (item) item.classList.toggle("config-item--disabled", !data.enabled);
            renderGestureMap(gestureConfig);
            showToast(`${key}: ${data.enabled ? "Enabled ✓" : "Disabled"}`, data.enabled ? "success" : "info");
        }
    } catch (err) {
        showToast("Failed to toggle", "error");
        checkbox.checked = !enabled;
    }
}

function onTypeChange(key, typeValue) {
    const actions = (actionCatalog[typeValue] || {}).actions || {};
    const actionSelect = document.getElementById(`action-${key}`);
    if (actionSelect) actionSelect.innerHTML = buildActionOptions(actions, "");
    const firstAction = Object.keys(actions)[0] || "";
    if (firstAction) updateParamFields(key, typeValue, firstAction);
    else document.getElementById(`params-${key}`).innerHTML = "";
}

function onActionChange(key, actionValue) {
    const typeValue = document.getElementById(`type-${key}`)?.value;
    updateParamFields(key, typeValue, actionValue);
}

function updateParamFields(key, typeValue, actionValue) {
    const paramDefs = (actionCatalog[typeValue]?.actions || {})[actionValue]?.params || {};
    const paramsEl = document.getElementById(`params-${key}`);
    if (paramsEl) paramsEl.innerHTML = buildParamFields(key, paramDefs, {});
}

async function saveGesture(key) {
    const typeValue = document.getElementById(`type-${key}`)?.value;
    const actionValue = document.getElementById(`action-${key}`)?.value;
    const description = document.getElementById(`desc-${key}`)?.value;
    const cooldown = parseInt(document.getElementById(`cooldown-${key}`)?.value) || 1500;
    const params = {};
    document.querySelectorAll(`#params-${key} [data-param]`).forEach(input => { params[input.dataset.param] = input.value; });
    const enabledEl = document.getElementById(`toggle-${key}`);
    const enabled = enabledEl ? enabledEl.checked : true;

    try {
        const res = await fetch(`/api/gestures/${key}`, {
            method: "PUT", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action_type: typeValue, action: actionValue, params, description, cooldown_ms: cooldown, enabled }),
        });
        const data = await res.json();
        if (data.success) {
            gestureConfig[key] = data.config;
            renderGestureMap(gestureConfig);
            const statusEl = document.getElementById(`save-status-${key}`);
            if (statusEl) { statusEl.classList.add("visible"); setTimeout(() => statusEl.classList.remove("visible"), 2000); }
            showToast(`${key} saved!`, "success");
        }
    } catch (err) { showToast("Save failed", "error"); }
}

// ─── Profiles Panel ─────────────────────────────────────────────────────────
async function loadProfilesPanel() {
    const profilesList = document.getElementById("profiles-list");
    const profilesLoading = document.getElementById("profiles-loading");
    if (profilesLoading) profilesLoading.style.display = "flex";

    try {
        const [profilesRes, combosRes] = await Promise.all([fetch("/api/profiles"), fetch("/api/combos")]);
        const profilesData = await profilesRes.json();
        const combosData = await combosRes.json();

        renderProfiles(profilesData.profiles, profilesData.active);
        renderCombos(combosData.combos);
    } catch (err) {
        showToast("Failed to load profiles", "error");
    } finally {
        if (profilesLoading) profilesLoading.style.display = "none";
    }
}

function renderProfiles(profiles, active) {
    const list = document.getElementById("profiles-list");
    if (!list) return;
    let html = "";
    for (const p of profiles) {
        const isActive = p.name === active;
        html += `<div class="config-item ${isActive ? "" : "config-item--disabled"}" style="opacity:${isActive ? 1 : 0.7}">
            <div class="config-item__header" style="cursor:default">
                <span class="config-item__emoji">${isActive ? "✅" : "📁"}</span>
                <div class="config-item__info">
                    <div class="config-item__name">${p.name}</div>
                    <div class="config-item__desc">${isActive ? "Active profile" : "Click Activate to switch"}</div>
                </div>
                <div class="config-item__controls" style="gap:.5rem">
                    ${!isActive ? `<button class="btn btn--primary btn--sm" onclick="activateProfile('${p.name}')">Activate</button>` : `<span class="config-type-badge config-type-badge--soundboard">ACTIVE</span>`}
                    ${p.name !== "default" ? `<button class="btn btn--danger btn--sm" onclick="deleteProfile('${p.name}')">✕</button>` : ""}
                </div>
            </div>
        </div>`;
    }
    list.innerHTML = html;
}

function renderCombos(combos) {
    const list = document.getElementById("combos-list");
    if (!list) return;
    if (!combos || combos.length === 0) {
        list.innerHTML = `<div class="config-item"><div class="config-item__header" style="cursor:default"><span class="config-item__emoji">💡</span><div class="config-item__info"><div class="config-item__name">No combos configured</div><div class="config-item__desc">Combos are defined in gestures.json settings.combos</div></div></div></div>`;
        return;
    }
    let html = "";
    for (const c of combos) {
        const seqEmojis = c.sequence.map(g => GESTURE_EMOJIS[g] || g).join(" → ");
        html += `<div class="config-item">
            <div class="config-item__header" style="cursor:default">
                <span class="config-item__emoji">⚡</span>
                <div class="config-item__info">
                    <div class="config-item__name">${c.description || c.name}</div>
                    <div class="config-item__desc">${seqEmojis} (${c.timeout_ms}ms)</div>
                    <div class="config-item__badges">
                        <span class="config-type-badge config-type-badge--${c.action_type}">${ACTION_TYPE_LABELS[c.action_type] || c.action_type}</span>
                        <span class="config-type-badge" style="background:rgba(255,255,255,.05);color:var(--text-muted);border:1px solid var(--bg-glass-border)">${c.action}</span>
                    </div>
                </div>
                <div class="config-item__controls">
                    <button class="btn btn--danger btn--sm" onclick="deleteCombo('${c.name}')">✕</button>
                </div>
            </div>
        </div>`;
    }
    list.innerHTML = html;
}

async function createProfile() {
    const input = document.getElementById("new-profile-name");
    const name = input.value.trim();
    if (!name) { showToast("Enter a profile name", "error"); return; }
    try {
        const res = await fetch("/api/profiles", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
        const data = await res.json();
        if (data.success) { showToast(`Profile "${name}" created`, "success"); input.value = ""; loadProfilesPanel(); }
        else showToast("Failed to create profile", "error");
    } catch (err) { showToast("Error creating profile", "error"); }
}

async function activateProfile(name) {
    try {
        const res = await fetch(`/api/profiles/${name}/activate`, { method: "POST" });
        const data = await res.json();
        if (data.success) { showToast(`Switched to "${name}"`, "success"); loadProfilesPanel(); loadConfigPanel(); }
    } catch (err) { showToast("Failed to switch profile", "error"); }
}

async function deleteProfile(name) {
    if (!confirm(`Delete profile "${name}"?`)) return;
    try {
        const res = await fetch(`/api/profiles/${name}`, { method: "DELETE" });
        const data = await res.json();
        if (data.success) { showToast(`Deleted "${name}"`, "success"); loadProfilesPanel(); }
    } catch (err) { showToast("Failed to delete", "error"); }
}

async function deleteCombo(name) {
    try {
        const res = await fetch(`/api/combos/${name}`, { method: "DELETE" });
        const data = await res.json();
        if (data.success) { showToast(`Combo deleted`, "success"); loadProfilesPanel(); }
    } catch (err) { showToast("Failed to delete combo", "error"); }
}

// ─── Settings ───────────────────────────────────────────────────────────────
async function loadSettings() {
    try {
        const res = await fetch("/api/settings");
        const data = await res.json();
        const faceEl = document.getElementById("setting-face-detection");
        const dynEl = document.getElementById("setting-dynamic-gestures");
        const confEl = document.getElementById("setting-confidence");
        const holdEl = document.getElementById("setting-hold-frames");
        if (faceEl) faceEl.checked = data.face_detection_enabled;
        if (dynEl) dynEl.checked = data.dynamic_gestures_enabled;
        if (confEl) confEl.value = data.confidence_threshold;
        if (holdEl) holdEl.value = data.gesture_hold_frames;
    } catch (err) { console.warn("Could not load settings:", err); }
}

async function updateSetting(key, value) {
    try {
        const body = {};
        body[key] = value;
        const res = await fetch("/api/settings", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        const data = await res.json();
        if (data.success) showToast(`Setting updated: ${key}`, "success");
    } catch (err) { showToast("Failed to update setting", "error"); }
}

// ─── Logs ──────────────────────────────────────────────────────────────────
function updateLogs(logs) {
    if (!logs || logs.length === 0) { if (dom.logEmpty) dom.logEmpty.style.display = "flex"; return; }
    if (dom.logEmpty) dom.logEmpty.style.display = "none";
    const logsKey = JSON.stringify(logs);
    if (logsKey === JSON.stringify(previousLogs)) return;

    let html = "";
    for (const log of logs) {
        const emoji = GESTURE_EMOJIS[log.gesture] || "⚡";
        html += `<div class="log-entry">
            <span class="log-entry__time">[${log.time}]</span>
            <span class="log-entry__gesture">${emoji} ${log.gesture}</span>
            <span class="log-entry__arrow">→</span>
            <span class="log-entry__action">${log.action}</span>
        </div>`;
    }
    dom.logsContainer.innerHTML = html;
}

function clearLogs() {
    dom.logsContainer.innerHTML = `<div class="log-empty" id="log-empty"><svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.3"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg><p>No actions triggered yet.<br>Show a gesture to get started!</p></div>`;
    previousLogs = [];
}

// ─── Init ──────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", async () => {
    connectWebSocket();
    try {
        const [gesturesRes, catalogRes] = await Promise.all([fetch("/api/gestures"), fetch("/api/action-types")]);
        gestureConfig = await gesturesRes.json();
        actionCatalog = await catalogRes.json();
        renderGestureMap(gestureConfig);
    } catch (e) { console.warn("Could not load initial config:", e); }
});
