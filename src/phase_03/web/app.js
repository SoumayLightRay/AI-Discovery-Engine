import { createSearch } from "./search.js";

const API = /^(localhost|127\.0\.0\.1)$/.test(location.hostname) ? "" : "https://discovery-engine-api-mk0d.onrender.com";
const SHOW = 3;
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};
const load = (file) => fetch(`data/${file}`).then((r) => { if (!r.ok) throw new Error(file); return r.json(); });

/* ---- the 36 people ---- */
const HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-8.5-5.4-8.5-11.4A4.9 4.9 0 0 1 12 6.4a4.9 4.9 0 0 1 8.5 3.2C20.5 15.6 12 21 12 21z"/></svg>';

function drawPeople({ people, groups }) {
  const box = $("hearts");
  const hearts = Array.from({ length: people }, () => { const h = el("span"); h.innerHTML = HEART; return h; });
  // Those who still want the item come first, so the opening picture is one solid block.
  const first = groups.still_want_it;
  const order = [...first, ...[...hearts.keys()].filter((i) => !first.includes(i))];
  box.append(...order.map((i) => hearts[i]));
  const buttons = [...document.querySelectorAll("[data-group]")];
  const pick = (button) => {
    const on = new Set(groups[button.dataset.group]);
    hearts.forEach((h, i) => h.classList.toggle("on", on.has(i)));
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    box.setAttribute("aria-label", `${on.size} of ${people} people ${button.textContent.replace(/^\s*\d+\s*/, "")}`);
  };
  buttons.forEach((b) => b.addEventListener("click", () => pick(b)));
  pick(buttons[0]);
}

/* ---- bars ---- */
function drawBars(table, rows) {
  const most = Math.max(...rows.map((r) => r.count));
  table.tBodies[0].append(...rows.map((r) => {
    const bar = el("i"); bar.style.width = `${(100 * r.count) / most}%`;
    const row = el("tr", { className: r.className || "" }, el("th", { scope: "row" }, r.label), el("td", {}, bar), el("td", { className: "n" }, String(r.count)));
    if (r.id) row.dataset.topic = r.id;
    return row;
  }));
}

const REASONS = {
  "Waiting for a sale or discount": "Waiting for a sale", "Wanted to compare other options": "Comparing options", "Price felt too high": "Price felt too high",
  "Unsure about size or fit": "Unsure about size or fit", "Unsure it suited me or my style": "Unsure it suits me", "Unsure about quality/material": "Unsure about quality",
  "Got distracted or forgot": "Forgot about it", "Waiting for right time": "Not the right time", "It became unavailable / went out of stock": "Out of stock",
};

/* ---- reviews ---- */
function reviewItem(r) {
  const where = r.d ? `${r.s}, ${new Date(r.d + "T00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}` : r.s;
  const text = r.x.length > 420 ? r.x.slice(0, 400).replace(/\s\S*$/, "") + " …" : r.x;
  return el("li", {}, text, el("small", {}, `${where}, review ${r.id}`));
}

let summaries = null; // whether the server can write summaries: unknown until asked
const askServer = () => (summaries ??= fetch(`${API}/api/health`).then((r) => r.json()).then((h) => Boolean(h.summaries)).catch(() => false));

function show(title, list, question) {
  const box = $("answer");
  const items = el("ol", {}, ...list.slice(0, SHOW).map(reviewItem));
  box.replaceChildren(el("h3", {}, title), items);
  let shown = SHOW;
  if (list.length > shown) {
    const more = el("button", { type: "button", className: "more" }, "Show more");
    more.addEventListener("click", () => {
      items.append(...list.slice(shown, shown + 10).map(reviewItem));
      shown += 10;
      if (shown >= list.length) more.remove();
    });
    box.append(more);
  }
  if (question && list.length) askServer().then((can) => { if (can && items.isConnected) box.append(summaryButton(question, list, items)); });
}

function summaryButton(question, list, items) {
  const button = el("button", { type: "button", className: "more" }, "Write a summary");
  button.addEventListener("click", async () => {
    button.disabled = true;
    button.textContent = "Writing…";
    let text = null;
    try {
      const reply = await fetch(`${API}/api/summary`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ query: question, ids: list.slice(0, 10).map((r) => r.id) }) });
      if (reply.ok) text = (await reply.json()).summary;
    } catch { /* handled below */ }
    items.before(el("p", { className: text ? "summary" : "note" }, text ? `${text} (Written by AI from the reviews below.)` : "The summary didn't work this time. The reviews below are the full results."));
    button.remove();
  });
  return button;
}

function setUpReviews(reviews, summary) {
  const topics = summary.reviews.problems_by_topic.filter((t) => t.count > 2);
  const table = $("topics");
  drawBars(table, topics.map((t) => ({ id: t.id, count: t.count, label: el("button", { type: "button" }, t.name) })));
  const mark = (row) => table.querySelectorAll("tr").forEach((r) => (r === row ? r.setAttribute("aria-current", "true") : r.removeAttribute("aria-current")));
  table.addEventListener("click", (e) => {
    const row = e.target.closest("button")?.closest("tr");
    if (!row) return;
    const topic = topics.find((t) => t.id === Number(row.dataset.topic));
    mark(row);
    const list = reviews.filter((r) => r.p && r.t.includes(topic.id)).sort((a, b) => a.t.indexOf(topic.id) - b.t.indexOf(topic.id));
    show(`${list.length} complaints about ${topic.name.toLowerCase()}`, list);
    $("answer").scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  });

  const search = createSearch(reviews);
  $("q").addEventListener("focus", askServer, { once: true }); // wakes the free server while the visitor types
  $("ask").addEventListener("submit", (e) => {
    e.preventDefault();
    const question = $("q").value.trim() || $("q").placeholder;
    mark(null);
    const list = search(question);
    show(list.length ? `Best matches for “${question}”` : `Nothing matches “${question}”. Try one plain word, like refund, size or fake.`, list, question);
  });
  const example = $("q").placeholder;
  show(`Best matches for “${example}”`, search(example));
}

const summary = await load("summary.json");
drawPeople(summary.survey);
drawBars($("reasons"), summary.survey.reasons.filter((r) => REASONS[r.name]).map((r) => ({ count: r.count, label: REASONS[r.name], className: r.name.startsWith("Unsure") ? "doubt" : "" })));
load("reviews.json").then((reviews) => setUpReviews(reviews, summary))
  .catch(() => $("answer").replaceChildren(el("p", { className: "note" }, "The reviews didn't load. Reload the page to try again.")));
