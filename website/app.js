import { noteKey, reviewPacket } from "./records.mjs";

const el = (id) => document.getElementById(id);
const modelNames = {
  spector2_max: "Specter2 max",
  specter_mfr: "Specter+MFR",
  tpms: "TPMS",
  acl: "ACL",
  mixture: "Learned mixture",
  selected_single: "Training-selected single",
  equal: "Fixed equal mixture",
};
const fmt = (n) => n.toLocaleString("en-US");
let index,
  packet,
  reviewerPosition = 0,
  profileIndex = 0,
  pairIndex = 0,
  budget = 20,
  queue = "disagreement";
let reveal = false,
  frame = 0,
  timer = null,
  requestNumber = 0;
const cache = new Map(),
  history = [],
  drafts = {};
const storageKey = "reviewer-lens-notes-v1-4fe17cd";
let notes = {},
  persistent = true;
try {
  notes = JSON.parse(localStorage.getItem(storageKey) || "{}");
  if (!notes || typeof notes !== "object" || Array.isArray(notes))
    throw Error("Invalid notes");
} catch {
  notes = {};
  persistent = false;
}

function stop() {
  if (timer) clearInterval(timer);
  timer = null;
  document.body.removeAttribute("data-playing");
  if (el("play")) el("play").textContent = "Explain the four model votes";
}
function hash(bytes) {
  return crypto.subtle
    .digest("SHA-256", bytes)
    .then((result) =>
      [...new Uint8Array(result)]
        .map((x) => x.toString(16).padStart(2, "0"))
        .join(""),
    );
}
function current() {
  return packet.cases[profileIndex];
}
function persist() {
  if (persistent) {
    try {
      localStorage.setItem(storageKey, JSON.stringify(notes));
    } catch {
      persistent = false;
    }
  }
}
function noteStatus(message = "") {
  el("note-state").textContent =
    `${message}${message ? " " : ""}${persistent ? "Notes stay in this browser until you clear them." : "Browser storage is unavailable; notes last for this page session only."}`;
}

function overview() {
  const summary = index.summary;
  const order = [
    "mixture",
    "selected_single",
    "equal",
    "spector2_max",
    "specter_mfr",
    "tpms",
    "acl",
  ];
  el("overview-plot").innerHTML = order
    .map(
      (name) =>
        `<div class="metric-row"><div><span>${modelNames[name]}</span><strong>${summary.losses[name].toFixed(4)}</strong></div><svg preserveAspectRatio="none" viewBox="0 0 100 5" role="img" aria-label="${modelNames[name]}, loss ${summary.losses[name].toFixed(6)}"><rect width="100" height="5" fill="#e1e7f0"/><rect width="${(100 * summary.losses[name]) / 0.35}" height="5" fill="${name === "equal" ? "#8b681e" : name === "selected_single" ? "#263348" : "#3d587e"}"/></svg></div>`,
    )
    .join("");
  const primary = summary.primary_mixture_minus_training_selected_single;
  el("primary-note").textContent =
    `Weighted pair loss, lower is better. Learned minus selected single: ${primary.estimate >= 0 ? "+" : ""}${primary.estimate.toFixed(4)}; conditional reviewer-bootstrap interval ${primary.conditional_reviewer_bootstrap95.map((x) => x.toFixed(4)).join(" to ")}. The interval crosses zero.`;
  el("reviewer").innerHTML = index.reviewers
    .map(
      (r, i) =>
        `<option value="${i}">${r.id} · ${r.papers} rated papers</option>`,
    )
    .join("");
  el("profile").innerHTML = Array.from(
    { length: 10 },
    (_, i) => `<option value="${i}">Profile ${i + 1} of 10</option>`,
  ).join("");
  el("cohort-note").textContent =
    `${summary.reviewer_loss_improved} reviewers improve, ${summary.reviewer_loss_worse} worsen, ${summary.reviewer_loss_tied} tie. These counts do not replace the weighted primary metric.`;
  el("control-table").innerHTML = order
    .map(
      (name) =>
        `<tr><td>${modelNames[name]}</td><td>${summary.losses[name].toFixed(6)}</td></tr>`,
    )
    .join("");
  const secondary = summary.secondary_disagreement_minus_single_margin_at20;
  el("oracle-note").textContent =
    `At the registered 20% budget, the disagreement queue’s oracle residual is ${summary.oracle_queue_remaining_losses.disagreement_20.toFixed(6)}, versus ${summary.oracle_queue_remaining_losses.single_margin_20.toFixed(6)} for the single-model-margin queue. Difference ${secondary.estimate.toFixed(6)}; conditional interval ${secondary.conditional_reviewer_bootstrap95.map((x) => x.toFixed(6)).join(" to ")}. Improvement is uncertain.`;
  el("validation-note").textContent =
    `Protocol ${index.freeze_commit.slice(0, 7)} preceded the first loss evaluation. Independent checks reconstructed ${fmt(index.validation.exact_pair_checks)} pairs, all ${index.validation.independent_training_grid_checks} training-grid checks and three bootstrap contrasts. The original source metric matched all 40 fixed-model/profile combinations. No neural models were rerun.`;
  cohortPlot();
}

function cohortPlot() {
  if (!index) return;
  const scale =
    Number(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    ) || 1;
  const width = Math.max(280, el("cohort-plot").clientWidth),
    height = 240 * scale;
  const values = index.reviewers.map(
    (r) => (r.mixture_loss ?? 0) - (r.single_loss ?? 0),
  );
  const maximum = Math.max(0.05, ...values.map(Math.abs)) * 1.1;
  const x = (i) => 45 * scale + (i * (width - 65 * scale)) / 57,
    y = (value) => 120 * scale - (value / maximum) * 85 * scale;
  let svg = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="cohort-title cohort-description"><title id="cohort-title">Reviewer loss differences</title><desc id="cohort-description">Learned mixture minus selected single, below zero is better. ${index.summary.reviewer_loss_improved} improve, ${index.summary.reviewer_loss_worse} worsen, ${index.summary.reviewer_loss_tied} tie.</desc>`;
  for (const value of [-maximum, 0, maximum])
    svg += `<line x1="${45 * scale}" x2="${width - 10 * scale}" y1="${y(value)}" y2="${y(value)}" stroke="${value === 0 ? "#576477" : "#c7cfdb"}"/><text x="${36 * scale}" y="${y(value) + 4 * scale}" text-anchor="end" font-family="Source Sans 3,sans-serif" font-size="${13 * scale}" fill="#576477">${value.toFixed(2)}</text>`;
  values.forEach((value, i) => {
    svg += `<line x1="${x(i)}" x2="${x(i)}" y1="${120 * scale}" y2="${y(value)}" stroke="${value > 0 ? "#8b681e" : "#3d587e"}" stroke-width="2"/><circle cx="${x(i)}" cy="${y(value)}" r="3" fill="${value > 0 ? "#8b681e" : "#3d587e"}"/>`;
  });
  el("cohort-plot").innerHTML = svg + "</svg>";
}

function votePlot() {
  const record = current(),
    pair = record.pairs[pairIndex],
    models = Object.keys(record.model_rank2);
  const width = Math.max(270, el("vote-plot").clientWidth),
    center = width / 2;
  const scale =
    Number(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    ) || 1;
  const height = 285 * scale,
    span = width / 2 - 25,
    maxRank = 2 * (packet.reviewer.papers.length - 1);
  let svg = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="votes-title votes-desc"><title id="votes-title">Four model rankings of this pair</title><desc id="votes-desc">Left favors Paper A, right favors Paper B. Dots are signed differences in within-reviewer tied ranks, not probabilities.</desc><g fill="#576477" font-family="Source Sans 3,sans-serif" font-size="${14 * scale}"><text x="0" y="${18 * scale}">${width / scale < 380 ? "Favors A" : "Paper A fits better"}</text><text x="${width}" y="${18 * scale}" text-anchor="end">${width / scale < 380 ? "Favors B" : "Paper B fits better"}</text></g><line x1="${center}" x2="${center}" y1="${33 * scale}" y2="${height - 14 * scale}" stroke="#c7cfdb" stroke-dasharray="4 4"/>`;
  models.forEach((model, i) => {
    const delta = pair.model_rank_differences[i],
      y = (63 + i * 57) * scale,
      x = center - (delta / maxRank) * span;
    const active = frame === 0 || i < frame,
      color = active ? "#3d587e" : "#7d8899";
    svg += `<g class="${frame === i + 1 ? "vote-active" : ""}"><text x="0" y="${y - 10 * scale}" fill="#263348" font-family="Source Sans 3,sans-serif" font-size="${14 * scale}">${modelNames[model]}</text><line x1="0" x2="${width}" y1="${y + 8 * scale}" y2="${y + 8 * scale}" stroke="#e1e7f0"/><line x1="${center}" x2="${x}" y1="${y + 8 * scale}" y2="${y + 8 * scale}" stroke="${color}" stroke-width="5"/><circle cx="${x}" cy="${y + 8 * scale}" r="5" fill="${color}"/></g>`;
  });
  el("vote-plot").innerHTML = svg + "</svg>";
}

function render() {
  if (!packet) return;
  const record = current(),
    pairs = record.pairs,
    selected =
      record.review_queues[queue][String(budget)].selected_pair_indices;
  if (pairIndex >= pairs.length) pairIndex = selected[0] ?? 0;
  const pair = pairs[pairIndex],
    papers = packet.reviewer.papers;
  el("reviewer").value = reviewerPosition;
  el("profile").value = profileIndex;
  el("queue").value = queue;
  el("previous-reviewer").disabled = reviewerPosition === 0;
  el("next-reviewer").disabled = reviewerPosition === 57;
  document
    .querySelectorAll("[data-budget]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", Number(b.dataset.budget) === budget),
    );
  el("pair").innerHTML = pairs
    .map(
      (p, i) =>
        `<option value="${i}">${selected.includes(i) ? `Queue ${selected.indexOf(i) + 1}` : "Other pair"} · P${p.i + 1} vs P${p.j + 1}</option>`,
    )
    .join("");
  el("pair").value = pairIndex;
  el("pair-list").innerHTML = selected
    .map(
      (i, k) =>
        `<button data-pair="${i}" aria-pressed="${i === pairIndex}">Paper ${pairs[i].i + 1} vs Paper ${pairs[i].j + 1}<span>Queue position ${k + 1}</span></button>`,
    )
    .join("");
  const den = pairs.reduce(
    (total, p) => total + 2 * Math.abs(p.truth_difference_quarters),
    0,
  );
  el("queue-note").textContent =
    `${selected.length}/${pairs.length} pair slots. Saved oracle residual in this profile: ${den ? (record.review_queues[queue][String(budget)].remaining_mixture_loss_units / den).toFixed(4) : "undefined; no expertise gaps"}. Perfect correction assumed; your notes do not change it.`;
  el("case-label").textContent =
    `${packet.reviewer.reviewer} · profile ${profileIndex + 1} · held-out fold ${record.fold + 1}`;
  el("paper-a").textContent = `Paper ${pair.i + 1}`;
  el("paper-b").textContent = `Paper ${pair.j + 1}`;
  el("paper-a-link").href =
    `https://www.semanticscholar.org/paper/${papers[pair.i].source_paper_id}`;
  el("paper-b-link").href =
    `https://www.semanticscholar.org/paper/${papers[pair.j].source_paper_id}`;
  const preference =
    pair.margins.mixture > 0
      ? "Paper A"
      : pair.margins.mixture < 0
        ? "Paper B"
        : "neither paper; it predicts a tie";
  el("prediction-note").textContent =
    `The held-out mixture favors ${preference}. ${pair.sign_disagreement === 2 ? "The four source models point in opposite directions." : pair.sign_disagreement === 1 ? "Some source models tie while others prefer a paper." : "The four source models agree on the ordering."} This is a rank comparison, not a probability of expertise.`;
  el("reveal").textContent = reveal
    ? "Hide recorded expertise"
    : "Reveal recorded expertise";
  el("reveal").setAttribute("aria-expanded", reveal);
  el("expertise").hidden = !reveal;
  el("expertise").textContent =
    `Original self-reported expertise: Paper A ${(papers[pair.i].expertise_quarters / 4).toFixed(2)}/5; Paper B ${(papers[pair.j].expertise_quarters / 4).toFixed(2)}/5. These are background ratings, not paper-quality scores. Mixture weighted pair-error units: ${pair.cost_units.mixture}.`;
  const key = noteKey(packet, profileIndex, pairIndex),
    note = drafts[key] ?? notes[key];
  el("preference").value = note?.preference ?? "unsure";
  el("note").value = note?.text ?? "";
  el("undo-note").disabled = history.length === 0;
  noteStatus(
    drafts[key]
      ? "Unsaved draft; save before exporting it."
      : notes[key]
        ? "A saved local note is loaded."
        : "No local note for this pair.",
  );
  el("exact-record").innerHTML =
    `<div class="table-scroll"><table><caption>Twice the within-reviewer rank difference, Paper A minus Paper B</caption><thead><tr><th scope="col">Policy</th><th scope="col">Signed margin</th><th scope="col">Weighted error units</th></tr></thead><tbody>${Object.entries(
      pair.margins,
    )
      .map(
        ([name, value]) =>
          `<tr><td>${modelNames[name]}</td><td>${value > 0 ? "+" : ""}${value}</td><td>${pair.cost_units[name]}</td></tr>`,
      )
      .join(
        "",
      )}</tbody></table></div><p>Mixture weights in source-model order: ${index.fits[record.fold].mixture_weights.join(", ")} / 4. Saved case hash: <span class="source-hash">${packet.case_canonical_sha256[profileIndex]}</span>.</p>`;
  el("play-state").textContent = frame
    ? `Model ${frame} of 4: ${modelNames[Object.keys(record.model_rank2)[frame - 1]]}`
    : "All four recorded model votes shown.";
  votePlot();
}

function selectPair(value) {
  stop();
  pairIndex = value;
  frame = 0;
  reveal = false;
  render();
}
function queueChanged() {
  stop();
  frame = 0;
  reveal = false;
  pairIndex =
    current().review_queues[queue][String(budget)].selected_pair_indices[0] ??
    0;
  render();
}

async function loadReviewer(position) {
  stop();
  const ticket = ++requestNumber;
  reviewerPosition = position;
  packet = undefined;
  el("desk").hidden = true;
  el("retry").hidden = true;
  el("load-state").textContent = `Loading ${index.reviewers[position].id}…`;
  reveal = false;
  frame = 0;
  try {
    const row = index.reviewers[position];
    let value = cache.get(row.id);
    if (!value) {
      const response = await fetch(row.file);
      if (!response.ok) throw Error(`HTTP ${response.status}`);
      const packed = await response.arrayBuffer();
      if ((await hash(packed)) !== row.sha256)
        throw Error("Packet checksum mismatch");
      const unpacked = await new Response(
        new Blob([packed])
          .stream()
          .pipeThrough(new DecompressionStream("gzip")),
      ).arrayBuffer();
      if ((await hash(unpacked)) !== row.uncompressed_sha256)
        throw Error("Unpacked checksum mismatch");
      value = JSON.parse(new TextDecoder().decode(unpacked));
      if (value.reviewer.reviewer !== row.id || value.cases.length !== 10)
        throw Error("Wrong recorded reviewer");
      cache.set(row.id, value);
    }
    if (ticket !== requestNumber) return;
    packet = value;
    pairIndex =
      current().review_queues[queue][String(budget)].selected_pair_indices[0] ??
      0;
    el("desk").hidden = false;
    el("load-state").textContent =
      `${row.id} loaded and checksums verified. Saved numerical evidence; no model runs or uploads.`;
    render();
  } catch (error) {
    if (ticket !== requestNumber) return;
    el("load-state").textContent =
      `This reviewer packet could not load (${error.message}). No stale comparison is shown. Restore the connection and retry.`;
    el("retry").hidden = false;
  }
}

async function load() {
  stop();
  index = undefined;
  packet = undefined;
  el("desk").hidden = true;
  el("cohort").hidden = true;
  el("retry").hidden = true;
  el("overview-plot").textContent = "Loading recorded results…";
  el("primary-note").textContent = "";
  try {
    const response = await fetch("index.json");
    if (!response.ok) throw Error(`HTTP ${response.status}`);
    const value = await response.json();
    if (value.reviewers.length !== 58 || !value.validation.pass)
      throw Error("Incomplete study index");
    index = value;
    overview();
    el("cohort").hidden = false;
    await loadReviewer(reviewerPosition);
  } catch (error) {
    el("overview-plot").textContent = "Recorded results unavailable.";
    el("load-state").textContent =
      `Study index could not load (${error.message}). Retry when the connection is restored.`;
    el("retry").hidden = false;
  }
}

document.addEventListener("input", (event) => {
  if (packet && ["note", "preference"].includes(event.target.id)) {
    drafts[noteKey(packet, profileIndex, pairIndex)] = {
      preference: el("preference").value,
      text: el("note").value,
    };
    noteStatus("Unsaved draft; save before exporting it.");
  }
});
document.addEventListener("change", (event) => {
  if (event.target.id === "reviewer") loadReviewer(Number(event.target.value));
  if (event.target.id === "profile") {
    profileIndex = Number(event.target.value);
    queueChanged();
  }
  if (event.target.id === "queue") {
    queue = event.target.value;
    queueChanged();
  }
  if (event.target.id === "pair") selectPair(Number(event.target.value));
});
document.addEventListener("click", (event) => {
  const pairButton = event.target.closest("[data-pair]"),
    budgetButton = event.target.closest("[data-budget]");
  if (pairButton) selectPair(Number(pairButton.dataset.pair));
  if (budgetButton) {
    budget = Number(budgetButton.dataset.budget);
    queueChanged();
  }
  if (event.target.closest("#retry")) {
    if (index) loadReviewer(reviewerPosition);
    else load();
  }
  if (event.target.closest("#previous-reviewer") && reviewerPosition > 0)
    loadReviewer(reviewerPosition - 1);
  if (event.target.closest("#next-reviewer") && reviewerPosition < 57)
    loadReviewer(reviewerPosition + 1);
  if (event.target.closest("#reveal")) {
    reveal = !reveal;
    render();
  }
  if (event.target.closest("#save-note") && packet) {
    const key = noteKey(packet, profileIndex, pairIndex);
    history.push({ key, previous: notes[key] ?? null });
    notes[key] = {
      preference: el("preference").value,
      text: el("note").value,
      recorded_at: new Date().toISOString(),
      provenance:
        "Local user review; not measured expertise or evaluated correction",
    };
    delete drafts[key];
    persist();
    el("undo-note").disabled = false;
    noteStatus("Local note saved.");
  }
  if (event.target.closest("#clear-note") && packet) {
    const key = noteKey(packet, profileIndex, pairIndex);
    if (notes[key]) {
      history.push({ key, previous: notes[key] });
      delete notes[key];
      delete drafts[key];
      persist();
      render();
      noteStatus("This note cleared; Undo can restore it.");
    } else noteStatus("There is no saved note to clear.");
  }
  if (event.target.closest("#undo-note") && history.length) {
    const entry = history.pop();
    delete drafts[entry.key];
    if (entry.previous) notes[entry.key] = entry.previous;
    else delete notes[entry.key];
    persist();
    render();
    noteStatus("Last note change undone.");
  }
  if (event.target.closest("#export") && packet) {
    const value = reviewPacket(
      index,
      packet,
      profileIndex,
      pairIndex,
      queue,
      budget,
      notes[noteKey(packet, profileIndex, pairIndex)] ?? null,
    );
    const blob = new Blob([JSON.stringify(value, null, 2) + "\n"], {
        type: "application/json",
      }),
      url = URL.createObjectURL(blob),
      a = document.createElement("a");
    a.href = url;
    a.download = `reviewer-lens-${packet.reviewer.reviewer}-profile-${profileIndex + 1}-pair-${pairIndex + 1}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  if (event.target.closest("#step")) {
    stop();
    frame = frame === 4 ? 1 : frame + 1;
    render();
  }
  if (event.target.closest("#play") && packet) {
    if (timer) {
      stop();
      return;
    }
    if (
      matchMedia("(prefers-reduced-motion:reduce)").matches ||
      event.detail === 0
    ) {
      frame = frame === 4 ? 1 : frame + 1;
      render();
      return;
    }
    frame = 1;
    document.body.setAttribute("data-playing", "true");
    render();
    el("play").textContent = "Pause explanation";
    timer = setInterval(() => {
      frame++;
      render();
      if (frame === 4) stop();
    }, 850);
  }
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
document.addEventListener("presentation-restored", () => {
  stop();
  render();
});
let resizeTimer;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    cohortPlot();
    if (packet) votePlot();
  }, 100);
});
load();
