const NAMES = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"];
const LEVELS = [0, 95, 135, 175, 215, 255];
const FLAGS = { 1: "bold", 2: "dim", 3: "italic", 7: "inverse", 8: "hidden", 9: "strike", 53: "overline" };
const OFF = { 22: ["bold", "dim"], 23: ["italic"], 24: ["underline"], 27: ["inverse"], 28: ["hidden"], 29: ["strike"], 55: ["overline"] };
const SEQUENCE = /\x1b(?:\[([0-?]*)[ -/]*([@-~])|\](.*?)(?:\x07|\x1b\\)|[PX^_].*?\x1b\\|[ -/]*([0-~]))|[\x00-\x1a\x1c-\x1f\x7f]|[^\x00-\x1f\x7f]/gsu;
const WIDE = /^(?:\p{Emoji_Presentation}|[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe6f\uff00-\uff60\uffe0-\uffe6]|[\u{20000}-\u{3fffd}])/u;
const JOINS = /^[\p{M}\u200d\ufe0f]/u;

function indexed(at) {
  if (at < 16) return `var(--ansi-${at < 8 ? "" : "bright-"}${NAMES[at % 8]})`;
  if (at > 231) return `rgb(${Array(3).fill((at - 232) * 10 + 8)})`;
  const cube = at - 16;
  return `rgb(${[cube / 36, cube / 6, cube].map((part) => LEVELS[Math.floor(part) % 6])})`;
}

function longColor(codes, parts) {
  if (parts.length > 1) return parts[1] === 5 ? indexed(parts[2]) : `rgb(${parts.slice(-3)})`;
  return codes.shift()?.[0] === 5 ? indexed(codes.shift()?.[0] ?? 0) : `rgb(${codes.splice(0, 3).map(([part]) => part)})`;
}

function styled(style, text) {
  const next = { ...style };
  const codes = text.split(";").map((code) => code.split(":").filter((part, at) => part || !at).map(Number));
  while (codes.length > 0) {
    const parts = codes.shift();
    const code = parts[0];
    if (code === 0) for (const name in next) delete next[name];
    else if (code === 4) next.underline = ["", "solid", "double", "wavy", "dotted", "dashed"][parts[1] ?? 1];
    else if (code === 21) next.underline = "double";
    else if (FLAGS[code]) next[FLAGS[code]] = true;
    else if (OFF[code]) for (const name of OFF[code]) delete next[name];
    else if (code === 38) next.color = longColor(codes, parts);
    else if (code === 48) next.background = longColor(codes, parts);
    else if (code === 58) next.line = longColor(codes, parts);
    else if (code === 39) delete next.color;
    else if (code === 49) delete next.background;
    else if (code === 59) delete next.line;
    else if (code >= 30 && code <= 37) next.color = indexed(code - 30);
    else if (code >= 40 && code <= 47) next.background = indexed(code - 40);
    else if (code >= 90 && code <= 97) next.color = indexed(code - 82);
    else if (code >= 100 && code <= 107) next.background = indexed(code - 92);
  }
  return next;
}

function screen(text) {
  const rows = [[]];
  let x = 0, y = 0, style = {}, saved = [0, 0, style], last = " ";
  const row = () => {
    while (rows.length <= y) rows.push([]);
    return rows[y];
  };
  const blank = () => ({ text: " ", style: style.background ? { background: style.background } : {} });
  const erase = (from, to) => {
    for (let at = from; at < Math.min(to, row().length); at += 1) rows[y][at] = blank();
  };
  const put = (character) => {
    if (JOINS.test(character) && x > 0) {
      row()[x - 1].text += character;
      return;
    }
    while (row().length < x) rows[y].push({ text: " ", style: {} });
    if (rows[y][x]?.text === "") rows[y][x - 1].text = " ";
    if (rows[y][x + 1]?.text === "") rows[y][x + 1].text = " ";
    rows[y][x] = { text: character, style };
    x += 1;
    if (WIDE.test(character)) {
      rows[y][x] = { text: "", style };
      x += 1;
    }
    last = character;
  };

  const moves = {
    A: (n) => { y -= n; }, B: (n) => { y += n; }, C: (n) => { x += n; }, D: (n) => { x -= n; },
    E: (n) => { y += n; x = 0; }, F: (n) => { y -= n; x = 0; }, G: (n) => { x = n - 1; }, d: (n) => { y = n - 1; },
    H: (n, m = 1) => { y = n - 1; x = (m || 1) - 1; },
    X: (n) => erase(x, x + n), P: (n) => { row().splice(x, n); }, b: (n) => { for (let i = 0; i < n; i += 1) put(last); },
    "@": (n) => { row().splice(x, 0, ...Array.from({ length: n }, blank)); },
    L: (n) => { rows.splice(y, 0, ...Array.from({ length: n }, () => [])); }, M: (n) => { rows.splice(y, n); },
    s: () => { saved = [x, y, style]; }, u: () => { [x, y, style] = saved; },
  };
  moves.f = moves.H;
  moves["`"] = moves.G;
  moves.a = moves.C;
  moves.e = moves.B;

  const control = (code, values) => {
    const mode = Number(values) || 0;
    if (code === "m") style = /^[<-?]/.test(values) ? style : { ...styled(style, values), ...(style.link && { link: style.link }) };
    else if (code === "K") {
      if (mode === 0) row().splice(x);
      else erase(0, mode === 1 ? x + 1 : Infinity);
    } else if (code === "J") {
      if (mode === 0) { row().splice(x); rows.splice(y + 1); }
      else if (mode === 1) { for (let at = 0; at < y; at += 1) rows[at] = []; erase(0, x + 1); }
      else rows.splice(0, Infinity, []);
    } else if (!/^[<-?]/.test(values)) {
      const [n, ...rest] = values.split(";").map(Number);
      moves[code]?.(n || 1, ...rest);
    }
    x = Math.max(0, x);
    y = Math.max(0, y);
  };

  for (const [part, values, code, command, single] of text.matchAll(SEQUENCE)) {
    if (code) control(code, values);
    else if (command !== undefined) {
      const link = command.match(/^8;[^;]*;(.*)$/s);
      if (link) style = { ...style, link: /^https?:/.test(link[1]) ? link[1] : undefined };
    } else if (single === "7") control("s", "");
    else if (single === "8") control("u", "");
    else if (single === "D" || single === "E") { y += 1; if (single === "E") x = 0; }
    else if (single === "M") y = Math.max(0, y - 1);
    else if (single === "c") { rows.splice(0, Infinity, []); x = y = 0; style = {}; }
    else if (part === "\n") { y += 1; x = 0; row(); }
    else if (part === "\r") x = 0;
    else if (part === "\b") x = Math.max(0, x - 1);
    else if (part === "\t") x = (Math.floor(x / 8) + 1) * 8;
    else if (part >= " " && part !== "\x7f") put(part);
  }
  return rows;
}

function element({ text, style }) {
  const part = document.createElement(style.link ? "a" : "span");
  if (style.link) part.href = style.link;
  part.textContent = text;
  const names = ["bold", "dim", "italic", "hidden"].filter((name) => style[name]);
  if (names.length > 0) part.className = names.join(" ");
  const lines = [style.underline && "underline", style.strike && "line-through", style.overline && "overline"].filter(Boolean);
  if (lines.length > 0) {
    part.style.textDecoration = lines.join(" ");
    if (style.underline) part.style.textDecorationStyle = style.underline;
    if (style.line) part.style.textDecorationColor = style.line;
  }
  const [color, background] = style.inverse
    ? [style.background ?? "var(--surface)", style.color ?? "var(--text)"]
    : [style.color, style.background];
  if (color) part.style.color = color;
  if (background) part.style.backgroundColor = background;
  return part;
}

// Markdown turns a lone carriage return into a line break, so a line that begins by
// erasing itself replaces the line before.
function original(text) {
  return text
    .replace(/(?:\^\[|\\(?:e|x1b|033))(?=[[\]])/g, "\x1b")
    .replace(/\^M(?=$|\^\[|\x1b)/gm, "\r")
    .replace(/(?<!^\$ .*)\n(?=\x1b\[[02]?K)/gm, "\r");
}

function prompted(text) {
  return text.replace(/^\$ ([^\n\x1b]*)/gm, "\x1b[90m$\x1b[39m \x1b[1;97m$1\x1b[m");
}

function showTerminal(code) {
  const lines = screen(prompted(original(code.textContent)));
  while (lines.length > 1 && lines.at(-1).every((cell) => cell.text === " " && !cell.style.background)) lines.pop();
  const parts = [];
  for (const line of lines) {
    let run;
    for (const cell of line) {
      if (run?.style === cell.style) run.text += cell.text;
      else parts.push(run = { ...cell });
    }
    parts.push({ text: "\n", style: {} });
  }
  parts.pop();
  code.replaceChildren(...parts.map((part) => Object.keys(part.style).length > 0 ? element(part) : part.text));
}
