import { api } from "./api";
import { Player, Tactic, ScoutResponse, SquadGapReport, WatchlistEntry } from "./types";

let players: Player[] = [];
let tactics: Tactic[] = [];
let watchlist: WatchlistEntry[] = [];
let currentScout: ScoutResponse | null = null;
let activeCompareId: number | null = null;
let chartMode: "radar" | "subattributes" = "radar";
let activeTab: "scout" | "squad" | "watchlist" = "scout";

// Starea pentru Squad Gap Analysis
let selectedSquadIds: Set<number> = new Set([1, 10, 12, 15]); // Preselectat: Haaland, Pedri, Rodri, Saliba
let squadReport: SquadGapReport | null = null;

async function init() {
  [players, tactics, watchlist] = await Promise.all([
    api.getPlayers(),
    api.getTactics(),
    api.getWatchlist(),
  ]);
  renderShell();
  await handleRunScout();
}

function renderShell() {
  const root = document.getElementById("app")!;
  root.innerHTML = `
    <header class="mb-6 border-b border-slate-800 pb-4 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h1 class="text-3xl font-bold text-blue-400">Global Player Scout & Tactical Hub</h1>
        <p class="text-slate-400 text-sm mt-1">PostgreSQL • FastAPI • 18D Sub-Attributes • Tactical Fit • Squad Gap & PDF Export</p>
      </div>
      <nav class="flex gap-2 bg-slate-900 p-1.5 rounded-xl border border-slate-800">
        <button id="tab-scout" class="px-4 py-2 rounded-lg text-sm font-semibold transition">Scouting & Tactici</button>
        <button id="tab-squad" class="px-4 py-2 rounded-lg text-sm font-semibold transition">Squad Gap Analysis</button>
        <button id="tab-watchlist" class="px-4 py-2 rounded-lg text-sm font-semibold transition">Watchlist (<span id="wl-count">${watchlist.length}</span>)</button>
      </nav>
    </header>
    <main id="tab-content"></main>
  `;

  document.getElementById("tab-scout")!.onclick = () => switchTab("scout");
  document.getElementById("tab-squad")!.onclick = () => switchTab("squad");
  document.getElementById("tab-watchlist")!.onclick = () => switchTab("watchlist");
  updateTabButtons();
  renderActiveTab();
}

function switchTab(tab: "scout" | "squad" | "watchlist") {
  activeTab = tab;
  updateTabButtons();
  renderActiveTab();
}

function updateTabButtons() {
  (["scout", "squad", "watchlist"] as const).forEach((t) => {
    const btn = document.getElementById(`tab-${t}`)!;
    btn.className =
      t === activeTab
        ? "px-4 py-2 rounded-lg text-sm font-semibold bg-blue-600 text-white shadow"
        : "px-4 py-2 rounded-lg text-sm font-semibold text-slate-400 hover:text-white";
  });
  const countEl = document.getElementById("wl-count");
  if (countEl) countEl.textContent = String(watchlist.length);
}

function renderActiveTab() {
  const container = document.getElementById("tab-content")!;
  if (activeTab === "scout") renderScoutTab(container);
  else if (activeTab === "squad") renderSquadTab(container);
  else renderWatchlistTab(container);
}

function renderScoutTab(container: HTMLElement) {
  const selectedPlayerId = currentScout?.target.id ?? players[0]?.id ?? 1;

  container.innerHTML = `
    <div class="bg-slate-900 p-5 rounded-xl border border-slate-800 mb-6 grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
      <div class="md:col-span-4">
        <label class="block text-xs font-semibold uppercase text-slate-400 mb-1">1. Jucător de referință</label>
        <select id="playerSelect" class="w-full bg-slate-800 text-white px-3.5 py-2.5 rounded-lg border border-slate-700">
          ${players
            .map(
              (p) =>
                `<option value="${p.id}" ${p.id === selectedPlayerId ? "selected" : ""}>${p.name} (${p.team} • ${p.position})</option>`
            )
            .join("")}
        </select>
      </div>

      <div class="md:col-span-3">
        <label class="block text-xs font-semibold uppercase text-slate-400 mb-1">2. Filtru poziție</label>
        <select id="groupSelect" class="w-full bg-slate-800 text-white px-3.5 py-2.5 rounded-lg border border-slate-700">
          <option value="ALL">Toate pozițiile</option>
          <option value="FW">Atacanți (ST)</option>
          <option value="WING">Extreme (LW / RW)</option>
          <option value="MID">Mijlocași (CAM / CM / CDM)</option>
          <option value="DEF">Fundași (CB / LB / RB)</option>
        </select>
      </div>

      <div class="md:col-span-3">
        <label class="block text-xs font-semibold uppercase text-slate-400 mb-1">3. Evaluare pe Tactică</label>
        <select id="tacticSelect" class="w-full bg-slate-800 text-white px-3.5 py-2.5 rounded-lg border border-slate-700">
          ${tactics.map((t) => `<option value="${t.id}">${t.name}</option>`).join("")}
        </select>
      </div>

      <div class="md:col-span-2">
        <button id="runScoutBtn" class="w-full bg-blue-600 hover:bg-blue-500 text-white font-semibold py-2.5 px-4 rounded-lg transition">
          Analizează
        </button>
      </div>
    </div>

    <div id="scoutResults"></div>
  `;

  document.getElementById("runScoutBtn")!.onclick = handleRunScout;
  if (currentScout) renderScoutResults();
}

async function handleRunScout() {
  const playerSelect = document.getElementById("playerSelect") as HTMLSelectElement | null;
  const groupSelect = document.getElementById("groupSelect") as HTMLSelectElement | null;
  const tacticSelect = document.getElementById("tacticSelect") as HTMLSelectElement | null;

  const pId = playerSelect ? Number(playerSelect.value) : players[0].id;
  const group = groupSelect ? groupSelect.value : "ALL";
  const tId = tacticSelect ? Number(tacticSelect.value) : tactics[0]?.id;

  currentScout = await api.scoutPlayer(pId, group, tId);
  activeCompareId = currentScout.compared_with?.id ?? null;
  renderScoutResults();
}

function renderScoutResults() {
  const box = document.getElementById("scoutResults");
  if (!box || !currentScout) return;

  const target = currentScout.target;
  const chartImg =
    chartMode === "radar"
      ? currentScout.main_radar_base64
      : currentScout.subattributes_chart_base64;

  box.innerHTML = `
    <!-- Card Profil + Potrivire pe Tactici + Export PDF -->
    <div class="bg-slate-900 p-6 rounded-xl border border-slate-800 mb-6">
      <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-4">
        <div>
          <h2 class="text-2xl font-bold text-white">${target.name} <span class="text-sm font-normal text-blue-400">(${target.position} • ${target.age} ani)</span></h2>
          <p class="text-sm text-slate-400">${target.team} (${target.league}) • Valoare piață: <span class="text-emerald-400 font-semibold">€${target.market_value_eur_m}M</span></p>
        </div>
        <a href="${api.getPdfDownloadUrl(target.id)}" target="_blank"
           class="bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold px-4 py-2.5 rounded-lg inline-flex items-center gap-2 self-start">
          Descarcă Raport PDF
        </a>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        ${(target.tactical_fits || [])
          .map(
            (tf) => `
            <div class="bg-slate-800/80 p-3.5 rounded-lg border border-slate-700">
              <div class="flex justify-between items-center mb-1">
                <span class="text-xs font-bold text-slate-300">${tf.tactic_name}</span>
                <span class="text-sm font-extrabold text-amber-400">${tf.fit_percent}%</span>
              </div>
              <div class="w-full bg-slate-700 h-1.5 rounded-full overflow-hidden">
                <div class="bg-amber-400 h-full" style="width: ${tf.fit_percent}%"></div>
              </div>
            </div>`
          )
          .join("")}
      </div>
    </div>

    <!-- Grid Similitudine + Grafice Python -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <div class="lg:col-span-6 bg-slate-900 p-6 rounded-xl border border-slate-800">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold text-blue-300">Alternative Similare (18 Sub-atribute)</h3>
          <span class="text-xs text-slate-400">Click pentru comparație</span>
        </div>
        <div class="space-y-3">
          ${currentScout.matches
            .map((m) => {
              const p = m.player;
              const isSelected = p.id === activeCompareId;
              return `
              <div data-compare-id="${p.id}" class="compare-card p-3.5 rounded-lg flex justify-between items-center cursor-pointer transition ${
                isSelected ? "bg-slate-800 border-l-4 border-blue-500" : "bg-slate-800/40 hover:bg-slate-800/70"
              }">
                <div>
                  <p class="font-bold text-white">${p.name} <span class="text-xs text-slate-400">(${p.position} • €${p.market_value_eur_m}M)</span></p>
                  <p class="text-xs text-slate-400">${p.team} • Tactical Fit: <span class="text-amber-400 font-semibold">${m.selected_tactic_fit ?? "-"}%</span></p>
                </div>
                <div class="flex items-center gap-3">
                  <span class="text-base font-extrabold text-emerald-400">${m.similarity_percent}%</span>
                  <button data-wl-id="${p.id}" class="wl-add-btn text-xs bg-slate-700 hover:bg-amber-600 text-white px-2.5 py-1.5 rounded">
                    + Watchlist
                  </button>
                </div>
              </div>`;
            })
            .join("")}
        </div>
      </div>

      <div class="lg:col-span-6 bg-slate-900 p-6 rounded-xl border border-slate-800 flex flex-col items-center">
        <div class="flex items-center justify-between w-full mb-4">
          <h3 class="text-lg font-bold text-blue-300">Vizualizare Python (Matplotlib)</h3>
          <div class="flex gap-1 bg-slate-800 p-1 rounded-lg text-xs">
            <button id="btnRadarMode" class="px-2.5 py-1 rounded ${chartMode === "radar" ? "bg-blue-600 text-white" : "text-slate-400"}">Radar 6D</button>
            <button id="btnSubMode" class="px-2.5 py-1 rounded ${chartMode === "subattributes" ? "bg-blue-600 text-white" : "text-slate-400"}">Sub-atribute 18D</button>
          </div>
        </div>
        ${
          chartImg
            ? `<div class="bg-white p-3 rounded-xl"><img src="data:image/png;base64,${chartImg}" class="max-w-full h-auto" /></div>`
            : `<p class="text-slate-400 text-sm">Nu există date pentru grafic.</p>`
        }
      </div>
    </div>
  `;

  document.getElementById("btnRadarMode")!.onclick = () => {
    chartMode = "radar";
    renderScoutResults();
  };
  document.getElementById("btnSubMode")!.onclick = () => {
    chartMode = "subattributes";
    renderScoutResults();
  };

  document.querySelectorAll(".compare-card").forEach((el) => {
    el.addEventListener("click", async () => {
      const compareId = Number((el as HTMLElement).dataset.compareId);
      if (!currentScout || compareId === activeCompareId) return;
      const cmp = await api.comparePlayers(currentScout.target.id, compareId);
      activeCompareId = compareId;
      currentScout.compared_with = cmp.compared_with;
      currentScout.main_radar_base64 = cmp.main_radar_base64;
      currentScout.subattributes_chart_base64 = cmp.subattributes_chart_base64;
      renderScoutResults();
    });
  });

  document.querySelectorAll(".wl-add-btn").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const id = Number((btn as HTMLElement).dataset.wlId);
      await api.addToWatchlist(id);
      watchlist = await api.getWatchlist();
      updateTabButtons();
    });
  });
}

function renderSquadTab(container: HTMLElement) {
  container.innerHTML = `
    <div class="bg-slate-900 p-6 rounded-xl border border-slate-800 mb-6">
      <h2 class="text-xl font-bold text-blue-300 mb-2">Squad Gap Analysis (Identificare Puncte Slabe & Transferuri)</h2>
      <p class="text-sm text-slate-400 mb-4">Selectează jucătorii din nucleul echipei tale și tactica dorită pentru a identifica deficitele statistice și țintele optime de transfer.</p>

      <div class="grid grid-cols-1 md:grid-cols-12 gap-6">
        <div class="md:col-span-8">
          <p class="text-xs font-semibold uppercase text-slate-400 mb-2">Selectează jucătorii din lot (${selectedSquadIds.size} selectați):</p>
          <div class="grid grid-cols-2 sm:grid-cols-3 gap-2 max-h-60 overflow-y-auto p-2 bg-slate-950 rounded-lg border border-slate-800">
            ${players
              .map(
                (p) => `
                <label class="flex items-center gap-2 text-xs p-2 rounded bg-slate-900 hover:bg-slate-800 cursor-pointer">
                  <input type="checkbox" value="${p.id}" class="squad-chk accent-blue-500" ${selectedSquadIds.has(p.id) ? "checked" : ""} />
                  <span><b>${p.name}</b> (${p.position})</span>
                </label>`
              )
              .join("")}
          </div>
        </div>

        <div class="md:col-span-4 flex flex-col justify-between">
          <div>
            <label class="block text-xs font-semibold uppercase text-slate-400 mb-2">Sistem Tactic Țintă:</label>
            <select id="squadTacticSelect" class="w-full bg-slate-800 text-white px-3.5 py-2.5 rounded-lg border border-slate-700 mb-3">
              ${tactics.map((t) => `<option value="${t.id}">${t.name}</option>`).join("")}
            </select>
          </div>
          <button id="runGapBtn" class="w-full bg-blue-600 hover:bg-blue-500 text-white font-semibold py-2.5 px-4 rounded-lg">
            Rulează Analiza Lotului
          </button>
        </div>
      </div>
    </div>

    <div id="squadReportArea"></div>
  `;

  document.querySelectorAll(".squad-chk").forEach((chk) => {
    chk.addEventListener("change", () => {
      const id = Number((chk as HTMLInputElement).value);
      if ((chk as HTMLInputElement).checked) selectedSquadIds.add(id);
      else selectedSquadIds.delete(id);
    });
  });

  document.getElementById("runGapBtn")!.onclick = async () => {
    const tacticId = Number((document.getElementById("squadTacticSelect") as HTMLSelectElement).value);
    squadReport = await api.analyzeSquadGap(Array.from(selectedSquadIds), tacticId);
    renderSquadReport();
  };

  if (squadReport) renderSquadReport();
}

function renderSquadReport() {
  const area = document.getElementById("squadReportArea");
  if (!area || !squadReport) return;

  area.innerHTML = `
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <div class="lg:col-span-5 bg-slate-900 p-6 rounded-xl border border-slate-800">
        <div class="mb-4">
          <span class="text-xs uppercase text-slate-400">Scor Tactic Actual al Lotului</span>
          <p class="text-3xl font-extrabold text-amber-400">${squadReport.current_squad_tactical_fit}% <span class="text-sm font-normal text-slate-400">(${squadReport.tactic.name})</span></p>
        </div>
        <h3 class="text-base font-bold text-red-400 mb-3">Top 3 Deficite Identificate în Lot:</h3>
        <div class="space-y-3">
          ${squadReport.weaknesses
            .map(
              (w) => `
              <div class="bg-slate-800/70 p-3.5 rounded-lg border-l-4 border-red-500">
                <div class="flex justify-between font-bold text-sm">
                  <span>${w.attribute}</span>
                  <span class="text-red-400">Medie lot: ${w.squad_average}</span>
                </div>
                <p class="text-xs text-slate-400 mt-1">Importanță în ${squadReport!.tactic.name}: ${Math.round(w.tactical_weight * 100)}%</p>
              </div>`
            )
            .join("")}
        </div>
      </div>

      <div class="lg:col-span-7 bg-slate-900 p-6 rounded-xl border border-slate-800">
        <h3 class="text-lg font-bold text-emerald-400 mb-3">Transferuri Recomandate pentru Acoperirea Deficitelor</h3>
        <div class="space-y-3">
          ${squadReport.recommended_signings
            .map(
              (rec) => `
              <div class="bg-slate-800/70 p-4 rounded-lg flex justify-between items-center">
                <div>
                  <p class="font-bold text-white">${rec.player.name} <span class="text-xs text-slate-400">(${rec.player.position} • ${rec.player.team})</span></p>
                  <p class="text-xs text-slate-400">Acoperire puncte slabe: <b class="text-blue-400">${rec.weakness_coverage}</b> • Tactical Fit: <b class="text-amber-400">${rec.tactical_fit}%</b></p>
                </div>
                <div class="text-right">
                  <span class="text-base font-extrabold text-emerald-400">Impact: ${rec.impact_score}</span>
                  <p class="text-xs text-slate-400">€${rec.player.market_value_eur_m}M</p>
                </div>
              </div>`
            )
            .join("")}
        </div>
      </div>
    </div>
  `;
}

function renderWatchlistTab(container: HTMLElement) {
  container.innerHTML = `
    <div class="bg-slate-900 p-6 rounded-xl border border-slate-800">
      <h2 class="text-xl font-bold text-amber-400 mb-4">Watchlist Persistent (Salvat în PostgreSQL)</h2>
      ${
        watchlist.length === 0
          ? `<p class="text-slate-400 text-sm">Nu ai salvat încă niciun jucător în baza de date.</p>`
          : `<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              ${watchlist
                .map(
                  (item) => `
                  <div class="bg-slate-800 p-4 rounded-xl border border-slate-700 flex justify-between items-start">
                    <div>
                      <p class="font-bold text-lg text-white">${item.player.name}</p>
                      <p class="text-xs text-slate-400">${item.player.team} • ${item.player.position} • €${item.player.market_value_eur_m}M</p>
                      <a href="${api.getPdfDownloadUrl(item.player.id)}" target="_blank" class="inline-block mt-2 text-xs text-emerald-400 hover:underline">Exportă PDF &rarr;</a>
                    </div>
                    <button data-del-id="${item.player.id}" class="del-wl-btn text-xs text-red-400 hover:text-red-300 font-semibold">Șterge</button>
                  </div>`
                )
                .join("")}
            </div>`
      }
    </div>
  `;

  document.querySelectorAll(".del-wl-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = Number((btn as HTMLElement).dataset.delId);
      await api.removeFromWatchlist(id);
      watchlist = await api.getWatchlist();
      updateTabButtons();
      renderWatchlistTab(container);
    });
  });
}

init();