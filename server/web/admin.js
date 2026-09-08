"use strict";
let token = sessionStorage.getItem("fire-workshop-admin") || "";
let busy = false, overview;
const countKey = (n, one, many) => n === 1 ? one : many;
function renderAdmin() {
  if (!overview) return;
  text("registered", countKey(overview.board.individual.length, "{count} student", "{count} students"), {count: overview.board.individual.length});
  text("visible-count", countKey(overview.submitted.visible, "{count} student submitted", "{count} students submitted"), {count: overview.submitted.visible});
  text("hidden-count", countKey(overview.submitted.hidden, "{count} student submitted", "{count} students submitted"), {count: overview.submitted.hidden});
  $("start").disabled = overview.state.phase !== "setup";
  $("reveal").disabled = !["visible","waiting"].includes(overview.state.phase);
  $("finalize").disabled = !["closed","finalized"].includes(overview.state.phase);
  $("participants").replaceChildren();
  overview.board.individual.forEach(item => { const row = document.createElement("tr"); cells(row,[item.name,item.team,item.score.toFixed(1),item.submitted ? t("Yes") : t("No")]); $("participants").append(row); });
}
document.addEventListener("languagechange", renderAdmin);
async function refreshAdmin() {
  if (!token || busy) return;
  try {
    const data = await api("/api/admin/overview", undefined, token);
    $("login").hidden = true; $("controls").hidden = false; text("connection", "");
    setState(data.state);
    overview = data; renderAdmin();
    return true;
  } catch (error) { text("message", error.message); return false; }
}
$("login-form").onsubmit = async event => {
  event.preventDefault(); token = $("password").value;
  if (await refreshAdmin()) { sessionStorage.setItem("fire-workshop-admin",token); $("password").value = ""; text("message", ""); }
};
async function control(action) {
  if (busy) return;
  if (action === "new_session" && !confirm(t("Start a new workshop? The live ranking and the registration list will be cleared. Earlier records stay in the database."))) return;
  const visible = Math.round(Number($("visible-minutes").value) * 60), hidden = Math.round(Number($("hidden-minutes").value) * 60);
  if (!Number.isFinite(visible) || !Number.isFinite(hidden) || visible < 1 || hidden < 1) { text("message", "Enter a time limit greater than zero."); return; }
  busy = true; document.querySelectorAll("[data-action]").forEach(b => b.disabled = true);
  try {
    const result = await api("/api/admin/control",{action,visible_seconds:visible,hidden_seconds:hidden},token);
    setState(result.state);
    if (action === "reveal") text("message", "The hidden images are now available. Deadline {time}.", {time: {date: new Date(result.state.deadline * 1000)}});
    else text("message", action === "new_session" ? "New workshop created. Students register again from the student site." : "Saved.");
  } catch (error) { text("message", error.message); }
  finally { busy = false; await refreshAdmin(); }
}
document.querySelectorAll("[data-action]").forEach(button => button.onclick = () => control(button.dataset.action));
$("new-session").onclick = () => control("new_session");
$("short-test").onclick = () => { $("visible-minutes").value = "1"; $("hidden-minutes").value = "0.25"; text("message", "Test timings set: 1 minute for visible images, 15 seconds for hidden images. You can reveal the hidden images before the deadline."); };
$("logout").onclick = () => { sessionStorage.removeItem("fire-workshop-admin"); token = ""; overview = undefined; $("login").hidden = false; $("controls").hidden = true; };
$("export").onclick = async () => {
  try {
    const response = await fetch("/api/admin/submissions.csv",{headers:{Authorization:`Bearer ${token}`}});
    if (!response.ok) throw new Error("Export failed. Check your instructor password.");
    const url = URL.createObjectURL(await response.blob()), link = document.createElement("a");
    link.href = url; link.download = "submissions.csv"; link.click(); setTimeout(() => URL.revokeObjectURL(url),1000);
  } catch (error) { text("message", error.message); }
};
refreshAdmin(); setInterval(refreshAdmin,5000);
