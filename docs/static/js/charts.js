const OWN = "Astry";
const AVERAGE = "Average of all";
const LABEL_WIDTH = "6em";

function element(name, className, text = "") {
  const made = document.createElement(name);
  made.className = className;
  made.textContent = text;
  return made;
}

function readTable(table) {
  const cells = (row) => [...row.cells].map((cell) => cell.textContent.trim());
  const [, ...languages] = cells(table.tHead.rows[0]);
  const programs = new Map();
  for (const row of table.tBodies[0].rows) {
    const [program, ...values] = cells(row);
    const numbers = values.map(Number);
    const best = Math.min(...numbers);
    programs.set(program, numbers.map((value, at) => (
      { language: languages[at], value: values[at], ratio: value / best }
    )));
  }
  return programs;
}

function averages(programs) {
  const all = [...programs.values()];
  const means = all[0].map((_, at) => {
    const product = all.reduce((total, results) => total * results[at].ratio, 1);
    return product ** (1 / all.length);
  });
  const best = Math.min(...means);
  return all[0].map(({ language }, at) => ({ language, ratio: means[at] / best }));
}

function drawChart(chart, results, unit) {
  const widest = Math.max(...results.map(({ ratio }) => ratio));
  const ranked = [...results].sort((a, b) => a.ratio - b.ratio);
  chart.replaceChildren(...ranked.map(({ language, value, ratio }) => {
    const row = element("li", language === OWN ? "own" : "");
    const bar = element("span", "bar");
    bar.style.width = `calc((100% - ${LABEL_WIDTH}) * ${ratio / widest})`;
    const track = element("span", "track");
    track.append(bar, element("span", "ratio", `${ratio.toFixed(ratio < 10 ? 2 : 1)}×`));
    if (value) track.append(element("span", "value", `${value} ${unit}`));
    row.append(element("span", "language", language), track);
    return row;
  }));
}

const charts = [...document.querySelectorAll(".values")].map((holder) => {
  const table = holder.querySelector("table");
  const programs = readTable(table);
  const chart = element("ol", "chart");
  const hidden = element("div", "visually-hidden");
  hidden.append(table);
  holder.replaceChildren(chart, hidden);
  return { chart, programs, unit: holder.dataset.unit };
});

function draw(program) {
  for (const { chart, programs, unit } of charts) {
    drawChart(chart, programs.get(program) ?? averages(programs), unit);
  }
}

const picker = element("label", "picker", "Program");
const select = element("select", "");
select.append(...[AVERAGE, ...charts[0].programs.keys()].map((name) => new Option(name)));
select.addEventListener("change", () => draw(select.value));
picker.append(select);
document.getElementById("results-of").replaceWith(picker);
draw(AVERAGE);
