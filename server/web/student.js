"use strict";
if (new URLSearchParams(location.search).get("view") === "board") document.body.classList.add("board-only");
let board, mode = "teams", identity;
function displayIdentity(data) {
  identity = data;
  localStorage.setItem("fire-workshop-identity", JSON.stringify(data));
  $("registration").hidden = true; $("identity").hidden = false;
  $("identity-name").textContent = data.name; $("identity-team").textContent = data.team;
  $("team-code").textContent = data.team_code;
  $("notebook-details").value = `NAME = ${JSON.stringify(data.name)}\nTEAM = ${JSON.stringify(data.team)}\nSTUDENT_CODE = ${JSON.stringify(data.student_code)}`;
}
$("join-form").addEventListener("submit", async event => {
  event.preventDefault(); event.submitter.disabled = true; text("join-message", "");
  try { displayIdentity(await api("/api/join", Object.fromEntries(new FormData(event.target)))); await refresh(); }
  catch (error) { text("join-message", error.message); }
  finally { event.submitter.disabled = false; }
});
$("restore-form").addEventListener("submit", async event => {
  event.preventDefault(); event.submitter.disabled = true;
  try { displayIdentity(await api("/api/me", Object.fromEntries(new FormData(event.target)))); text("join-message", ""); }
  catch (error) { text("join-message", error.message); }
  finally { event.submitter.disabled = false; }
});
$("copy-details").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText($("notebook-details").value); text("copy-details", "Copied"); }
  catch { $("notebook-details").select(); text("copy-details", "Selected. Press Ctrl+C or Cmd+C to copy."); }
});
function renderBoard() {
  if (!board) return;
  text("benchmark", board.split === "hidden" ? "Hidden images (final)" : "Visible images");
  text("board-note", mode === "teams" ? "A team's score is the median of its members' best scores (1 to 3 people)." : "Each student's best score on the images currently being scored.");
  $("teams-tab").setAttribute("aria-selected", String(mode === "teams"));
  $("individual-tab").setAttribute("aria-selected", String(mode === "individual"));
  const headings = mode === "teams" ? ["Rank", "Team", "Score", "Submitted"] : ["Rank", "Student", "Team", "Score"];
  const head = document.createElement("tr"); headings.forEach(heading => { const th = document.createElement("th"); th.textContent = t(heading); head.append(th); });
  $("board-head").replaceChildren(head); $("board-body").replaceChildren();
  board[mode].forEach(item => {
    const tr = document.createElement("tr");
    cells(tr, mode === "teams" ? [item.rank,item.team,item.score.toFixed(1),`${item.submitted}/${item.members}`] : [item.rank,item.name,item.team,item.score.toFixed(1)]);
    tr.children[mode === "teams" ? 2 : 3].classList.add("score");
    $("board-body").append(tr);
  });
  $("board-empty").hidden = board[mode].length > 0;
}
async function refresh() {
  try {
    board = await api("/api/leaderboard"); setState(board.state); renderBoard();
    $("hidden-steps").hidden = board.state.phase !== "hidden";
    text("updated", "Updated {time}", {time: {date: new Date()}});
    text("connection", "");
    if (identity && identity.session !== board.state.session) {
      identity = null; localStorage.removeItem("fire-workshop-identity");
      $("registration").hidden = false; $("identity").hidden = true;
      text("join-message", "A new workshop has started. Please register again.");
    }
  } catch (error) { text("connection", "Connection interrupted. Showing the last update. {error}", {error: {key: error.message}}); }
}
$("teams-tab").onclick = () => {mode = "teams"; renderBoard();};
$("individual-tab").onclick = () => {mode = "individual"; renderBoard();};
$("refresh").onclick = refresh;
document.addEventListener("languagechange", renderBoard);
async function initialize() {
  try {
    const saved = JSON.parse(localStorage.getItem("fire-workshop-identity") || "null");
    if (saved) displayIdentity(await api("/api/me", {student_code:saved.student_code}));
  } catch { text("join-message", "Join this workshop or restore a current student code."); }
  await refresh(); setInterval(refresh, 5000);
}
initialize();
