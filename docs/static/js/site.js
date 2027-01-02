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

for (const block of document.querySelectorAll(".text pre")) {
  const wrapper = document.createElement("div");
  wrapper.className = "code";
  block.replaceWith(wrapper);
  block.tabIndex = 0;
  const terminal = block.querySelector("[data-lang=terminal]");
  if (terminal) showTerminal(terminal);
  const buttons = document.createElement("div");
  buttons.className = "copies";
  buttons.append(...copyButtons(block));
  wrapper.append(block, buttons);
}
