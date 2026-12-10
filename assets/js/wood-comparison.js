(() => {
  const comparison = document.getElementById("wood-comparison");
  const wood = document.getElementById("wood");
  if (!comparison || !wood) return;

  const species = [
    { value: "american-white-oak", short: "Белый дуб", alt: "Светлая древесина с выраженным рисунком волокон" },
    { value: "hard-maple", short: "Клён", alt: "Светлая древесина с тонким рисунком волокон" },
    { value: "walnut", short: "Орех", alt: "Коричневая древесина с тёмными волокнами" },
  ].map((item) => {
    const option = wood.querySelector(`option[value="${item.value}"]`);
    return { ...item, name: option.label, finish: option.dataset.blenderFinish };
  });

  const status = comparison.querySelector(".wood-comparison__status");
  const samples = [...comparison.querySelectorAll(".wood-comparison__sample")].map((sample) => ({
    select: sample.querySelector("select"),
    image: sample.querySelector("img"),
    caption: sample.querySelector("figcaption"),
    apply: sample.querySelector("button"),
    initial: sample.dataset.wood,
  }));

  function updateSelection() {
    for (const { select, apply } of samples) {
      const material = species.find(({ value }) => value === select.value);
      const selected = material.value === wood.value;
      apply.textContent = selected ? "Выбрано" : "Выбрать";
      apply.setAttribute("aria-label", `${apply.textContent} для ступеней: ${material.name}`);
      apply.setAttribute("aria-disabled", String(selected));
    }
  }

  for (const { select, image, caption, apply, initial } of samples) {
    for (const { value, short } of species) select.add(new Option(short, value));
    select.value = initial;
    select.hidden = false;
    apply.hidden = false;

    select.addEventListener("change", () => {
      const material = species.find(({ value }) => value === select.value);
      image.src = `./assets/media/blender/wood-sample-${material.finish}.webp`;
      image.alt = material.alt;
      caption.textContent = material.name;
      updateSelection();
    });

    apply.addEventListener("click", () => {
      if (wood.value === select.value) return;
      wood.value = select.value;
      wood.dispatchEvent(new Event("change", { bubbles: true }));
      status.textContent = `Материал ступеней — ${wood.selectedOptions[0].label}.`;
    });
  }

  wood.addEventListener("change", () => {
    status.textContent = "";
    updateSelection();
  });
  updateSelection();

  function openFromHash() {
    if (location.hash === "#wood-comparison") comparison.open = true;
  }

  openFromHash();
  window.addEventListener("hashchange", openFromHash);
  const shortcut = document.querySelector(".wood-comparison__shortcut");
  shortcut.addEventListener("click", (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    comparison.open = true;
    if (location.hash !== shortcut.hash) history.pushState(null, "", shortcut.hash);
    comparison.querySelector("summary").focus({ preventScroll: true });
    comparison.scrollIntoView({ block: "start" });
  });
})();
