(() => {
  "use strict";

  const phases = [
    { status: "Сборка каркаса", lift: 0.18, stagger: 0 },
    { status: "Установка ступеней", lift: 0.24, stagger: 0.48 },
    { status: "Установка отделки", lift: 0.14, stagger: 0.16 },
    { status: "Установка ограждения", lift: 0.19, stagger: 0.26 },
    { status: "Установка подсветки", lift: 0.08, stagger: 0.24 },
  ];
  const assemblyDuration = 3500;
  const steadyLight = 1.7;
  const idleLight = 0.35;

  window.createStairMotion = function createStairMotion({ render, button, status }) {
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    const idleButton = button?.textContent || "Показать сборку";
    const idleStatus = status?.textContent || "";
    let visible = false;
    let frameId = null;
    let previousTime = null;
    let dirty = false;
    let assembly = null;
    let lights = [];
    let lightingMode = "off";
    let waveTime = 0;

    function say(message) {
      if (status && status.textContent !== message) status.textContent = message;
    }

    function showAssemblyButton(active) {
      if (!button) return;
      button.textContent = active ? "Остановить сборку" : idleButton;
      button.setAttribute("aria-pressed", String(active));
    }

    function canDraw() {
      return visible && !document.hidden;
    }

    function waveActive() {
      return lightingMode === "smart" && lights.length > 0 && !preference.matches;
    }

    function syncFrame() {
      if (canDraw() && (dirty || assembly || waveActive())) {
        if (frameId === null) frameId = window.requestAnimationFrame(update);
        return;
      }
      if (frameId !== null) window.cancelAnimationFrame(frameId);
      frameId = null;
      previousTime = null;
    }

    function setIntensity(material, value) {
      if (Math.abs(material.emissiveIntensity - value) < 0.005) return;
      material.emissiveIntensity = value;
      dirty = true;
    }

    function drawWave(delta) {
      waveTime += delta;
      const radius = 1.75;
      const distance = lights.length - 1 + radius * 2 + 1.3;
      const center = (waveTime / 160) % distance - radius;
      lights.forEach((material, index) => {
        const offset = Math.min(1, Math.abs(index - center) / radius);
        const pulse = (1 + Math.cos(Math.PI * offset)) * 0.5;
        setIntensity(material, idleLight + 3.8 * pulse);
      });
    }

    function finishAssembly(message) {
      if (assembly) {
        for (const part of assembly.parts) {
          part.object.position.set(...part.originalPosition);
          part.object.visible = part.originalVisible;
        }
        assembly = null;
        dirty = true;
      }
      showAssemblyButton(false);
      say(message);
    }

    function drawAssembly(delta) {
      assembly.elapsed += delta;
      if (assembly.elapsed >= assemblyDuration) {
        finishAssembly("Сборка завершена.");
        return;
      }
      const phaseIndex = Math.floor(assembly.elapsed / assembly.stageDuration);
      say(assembly.activePhases[phaseIndex].status);
      for (const part of assembly.parts) {
        const time = (assembly.elapsed - part.start) / part.duration;
        const shown = time >= 0;
        const progress = Math.max(0, Math.min(1, time));
        const eased = progress * progress * (3 - 2 * progress);
        const height = part.originalPosition[1] + part.lift * (1 - eased);
        if (part.object.visible !== shown || (shown && part.object.position.y !== height)) {
          part.object.visible = shown;
          if (shown) part.object.position.y = height;
          dirty = true;
        }
      }
    }

    function update(time) {
      frameId = null;
      if (canDraw()) {
        const delta = previousTime === null ? 0 : time - previousTime;
        previousTime = time;
        if (assembly) drawAssembly(delta);
        if (waveActive()) drawWave(delta);
        if (dirty) {
          dirty = false;
          render();
        }
      }
      syncFrame();
    }

    function stopAssembly() {
      finishAssembly(idleStatus);
      syncFrame();
    }

    function toggle(model) {
      if (assembly) {
        stopAssembly();
        return;
      }
      if (preference.matches) {
        say("Включено уменьшение движения. Лестница показана в собранном виде.");
        return;
      }
      const groups = phases.map(phase => ({ ...phase, objects: [] }));
      for (const object of model?.children || []) {
        const phase = object.userData.assemblyPhase;
        if (object.visible && Number.isInteger(phase) && groups[phase]) {
          groups[phase].objects.push(object);
        }
      }
      const activePhases = groups.filter(phase => phase.objects.length > 0);
      if (!activePhases.length) {
        say("Модель ещё загружается.");
        return;
      }
      const stageDuration = assemblyDuration / activePhases.length;
      const parts = activePhases.flatMap((phase, index) => {
        phase.objects.sort((a, b) => a.position.y - b.position.y);
        const stagger = phase.objects.length > 1 ? phase.stagger * stageDuration : 0;
        return phase.objects.map((object, partIndex) => ({
          object,
          originalPosition: [object.position.x, object.position.y, object.position.z],
          originalVisible: object.visible,
          start: stageDuration * index + stagger * partIndex / Math.max(1, phase.objects.length - 1),
          duration: stageDuration * 0.9 - stagger,
          lift: phase.lift,
        }));
      });
      assembly = { elapsed: 0, stageDuration, activePhases, parts };
      showAssemblyButton(true);
      say(activePhases[0].status);
      syncFrame();
    }

    function applySteadyLighting() {
      const level = lightingMode === "off" ? 0 : (waveActive() ? idleLight : steadyLight);
      lights.forEach(material => setIntensity(material, level));
    }

    function setLighting(strips, mode) {
      const materials = strips.map(strip => strip.material);
      if (mode === lightingMode && materials.length === lights.length
        && materials.every((material, index) => material === lights[index])) return;
      lights = materials;
      lightingMode = mode;
      waveTime = 0;
      applySteadyLighting();
      syncFrame();
    }

    function setVisible(nextVisible) {
      visible = nextVisible;
      syncFrame();
    }

    function handlePreference() {
      if (preference.matches && assembly) {
        finishAssembly("Включено уменьшение движения. Лестница показана в собранном виде.");
      }
      if (lightingMode === "smart") {
        waveTime = 0;
        applySteadyLighting();
      }
      syncFrame();
    }

    document.addEventListener("visibilitychange", syncFrame);
    if (preference.addEventListener) preference.addEventListener("change", handlePreference);
    else preference.addListener(handlePreference);

    return { toggle, stopAssembly, setLighting, setVisible };
  };
})();
