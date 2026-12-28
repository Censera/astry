const menu = document.querySelector(".menu");
const navigation = document.getElementById("navigation");

menu.addEventListener("click", () => {
  const isOpen = navigation.classList.toggle("is-open");
  menu.setAttribute("aria-expanded", isOpen);
});

navigation.addEventListener("click", (event) => {
  if (event.target.closest(".headings a")) {
    navigation.classList.remove("is-open");
    menu.setAttribute("aria-expanded", false);
  }
});

const current = navigation.querySelector("[aria-current]");
if (current && current.offsetTop > navigation.clientHeight) {
  navigation.scrollTop = current.offsetTop - navigation.clientHeight / 2;
}

function copyButton(name, text) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy";
  button.textContent = name;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Failed";
    }
    setTimeout(() => { button.textContent = name; }, 1500);
  });
  return button;
}

function copyButtons(block) {
  const text = block.textContent.trimEnd();
  if (!block.querySelector("[data-lang=terminal]")) return [copyButton("Copy", text)];
  const [first, ...output] = text.split("\n");
  const buttons = [copyButton("Copy command", first.replace("$ ", ""))];
  if (output.length > 0) buttons.push(copyButton("Copy output", output.join("\n")));
  return buttons;
}

function showChanges(block) {
  const rows = [...block.querySelectorAll(".giallo-l")].flatMap((line) => {
    const found = line.textContent.match(/^(\s+(\d+) ([-+]))( [^\n]*)/);
    return found ? [{ line, number: found[2], sign: found[3], text: found[4] }] : [];
  });
  let removed = [];
  for (const row of rows) {
    if (row.sign === "-") {
      if (row.number === removed[0]?.number || removed.at(-1)?.isDone) removed = [];
      removed.push(row);
      continue;
    }
    for (const old of removed) {
      if (old.number !== row.number) {
        let isIndent = true;
        mark(old.line, old.text, (character) => {
          isIndent &&= character === " ";
          return isIndent ? "" : "removed";
        });
      }
      old.isDone = true;
    }
    const kept = removed.find((old) => old.number === row.number)?.text ?? "";
    let at = 0;
    mark(row.line, row.text, (character) => {
      if (character !== kept[at]) return "added";
      at += 1;
      return "";
    });
  }
}

function mark(line, text, kindOf) {
  const parts = [];
  for (const character of text) {
    const kind = kindOf(character);
    if (parts.at(-1)?.className !== kind) {
      const part = document.createElement("span");
      part.className = kind;
      parts.push(part);
    }
    parts.at(-1).textContent += character;
  }
  const start = line.firstElementChild;
  const end = line.textContent.endsWith("\n") ? "\n" : "";
  line.replaceChildren(start, ...parts, end);
}

for (const block of document.querySelectorAll(".text pre")) {
  const wrapper = document.createElement("div");
  wrapper.className = "code";
  block.replaceWith(wrapper);
  block.tabIndex = 0;
  if (block.querySelector("[data-lang=terminal]")) showChanges(block);
  const buttons = document.createElement("div");
  buttons.className = "copies";
  buttons.append(...copyButtons(block));
  wrapper.append(block, buttons);
}
