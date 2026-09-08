"use strict";
const $ = id => document.getElementById(id);
async function api(path, body, token) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(path, {method: body === undefined ? "GET" : "POST", headers,
      body: body === undefined ? undefined : JSON.stringify(body), cache: "no-store", signal: AbortSignal.timeout(20000)});
  } catch { throw new Error("Network error. Check your connection and try again."); }
  // Errors carry the English source string; callers translate it when they display it.
  let data;
  try { data = await response.json(); } catch { data = {}; }
  if (!response.ok || data.error) throw new Error(data.error || "The request failed. Please try again.");
  return data;
}
const phaseNames = {setup:"Ready to join",visible:"Visible scoring",waiting:"Waiting for reveal",hidden:"Hidden scoring",closed:"Submissions closed",finalized:"Final results"};
let currentState, clockOffset = 0;
function renderPhase() {
  if (currentState && $("phase")) $("phase").textContent = t(phaseNames[currentState.phase] || currentState.phase);
}
function setState(state) {
  currentState = state;
  clockOffset = state.server_time * 1000 - Date.now();
  renderPhase();
  updateClock();
}
document.addEventListener("languagechange", renderPhase);
function updateClock() {
  if (!currentState || !$("countdown")) return;
  const active = ["visible", "hidden"].includes(currentState.phase);
  const remaining = active ? Math.max(0, Math.ceil(currentState.deadline - (Date.now() + clockOffset) / 1000)) : null;
  $("countdown").textContent = remaining === null ? "—" : `${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")}`;
}
function cells(row, values) {
  values.forEach((value, i) => { const td = document.createElement("td"); td.textContent = value; row.append(td); });
}
setInterval(updateClock, 1000);
