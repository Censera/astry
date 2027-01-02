const box = document.querySelector(".search");
const input = document.getElementById("search");
const results = document.getElementById("search-results");
const state = document.getElementById("search-state");
const MOST = 8;
let index = null;
let loading = null;
let selected = -1;

function load(path) {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = path;
    script.onload = resolve;
    script.onerror = reject;
    document.head.append(script);
  });
}

function prepare() {
  loading ??= load(box.dataset.library)
    .then(() => load(box.dataset.index))
    .then(() => { index = elasticlunr.Index.load(window.searchIndex); });
  return loading;
}

function close() {
  results.hidden = true;
  selected = -1;
  input.setAttribute("aria-expanded", false);
  input.removeAttribute("aria-activedescendant");
}

function open() {
  results.hidden = false;
  input.setAttribute("aria-expanded", true);
}

function select(at) {
  const entries = results.querySelectorAll("[role=option]");
  if (entries.length === 0) return;
  selected = (at + entries.length) % entries.length;
  entries.forEach((entry, i) => entry.setAttribute("aria-selected", i === selected));
  entries[selected].scrollIntoView({ block: "nearest" });
  input.setAttribute("aria-activedescendant", entries[selected].id);
}

function entryFor(found, at) {
  const item = document.createElement("li");
  item.id = `result-${at}`;
  item.setAttribute("role", "option");
  item.setAttribute("aria-selected", false);
  const link = document.createElement("a");
  link.href = found.ref;
  link.tabIndex = -1;
  link.textContent = found.doc.title;
  const about = document.createElement("span");
  about.textContent = found.doc.description || "";
  link.append(about);
  item.append(link);
  return item;
}

function show(message) {
  const item = document.createElement("li");
  item.className = "none";
  item.textContent = message;
  results.replaceChildren(item);
  state.textContent = message;
  open();
}

async function search() {
  const words = input.value.trim();
  if (words === "") return close();
  try {
    await prepare();
  } catch {
    loading = null;
    return show("The search index cannot be loaded");
  }
  if (words !== input.value.trim()) return;
  const found = index.search(words, {
    bool: "AND",
    expand: true,
    fields: { title: { boost: 4 }, description: { boost: 2 }, body: { boost: 1 } },
  }).slice(0, MOST);
  selected = -1;
  if (found.length === 0) return show("No results");
  results.replaceChildren(...found.map(entryFor));
  state.textContent = `${found.length} results`;
  open();
}

input.addEventListener("focus", () => { prepare().catch(() => { loading = null; }); });
input.addEventListener("input", search);
input.addEventListener("keydown", (event) => {
  if (event.key === "ArrowDown") select(selected + 1);
  else if (event.key === "ArrowUp") select(selected < 0 ? -1 : selected - 1);
  else if (event.key === "Enter") results.querySelectorAll("a")[Math.max(selected, 0)]?.click();
  else if (event.key === "Escape") { close(); return; }
  else return;
  event.preventDefault();
});

document.addEventListener("keydown", (event) => {
  const isTyping = event.target.closest("input, textarea");
  if (event.key === "/" && !isTyping && !event.ctrlKey && !event.metaKey && !event.altKey) {
    event.preventDefault();
    input.focus();
  }
});
document.addEventListener("click", (event) => { if (!box.contains(event.target)) close(); });
