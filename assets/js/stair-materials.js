(function () {
  "use strict";

  const moduleUrl = document.currentScript?.src
    || new URL("assets/js/stair-materials.js", document.baseURI).href;
  const legacyTextures = {
    oak: ["oak.jpg", "brightness(1.22) sepia(.12) saturate(1.05)"],
    ash: ["yasen.jpg", "brightness(1.02) saturate(.95)"],
    larch: ["listvennitsa.jpg", "brightness(.98) sepia(.08) saturate(1.1)"],
    walnut: ["american-walnut.webp", "brightness(.58) contrast(1.16) saturate(1.08)"]
  };
  const fallbackColors = {
    oak: ["#a87943", "#684827"],
    "american-white-oak": ["#bea579", "#826640"],
    "hard-maple": ["#dcc5a2", "#aa8e6e"],
    "warm-oak": ["#ba8b4e", "#80532b"],
    ash: ["#c39a69", "#80603d"],
    larch: ["#ae7950", "#714729"],
    walnut: ["#704b3c", "#3d2c27"]
  };

  function woodMapUrl(finish, kind) {
    return new URL(`../images/blender/wood/${encodeURIComponent(finish)}-${kind}.webp`, moduleUrl).href;
  }

  function setupTexture(THREE, texture, colorSpace, anisotropy) {
    texture.colorSpace = colorSpace;
    texture.wrapS = THREE.RepeatWrapping;
    texture.wrapT = THREE.RepeatWrapping;
    texture.repeat.set(1.2, 1);
    texture.anisotropy = anisotropy;
    return texture;
  }

  function fallbackTexture(THREE, colors, anisotropy) {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 256;
    const context = canvas.getContext("2d");
    if (!context) return null;

    const [base, grain] = colors;
    context.fillStyle = base;
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.strokeStyle = grain;
    for (let index = 0; index < 48; index += 1) {
      const start = index * 37 % canvas.width;
      const bend = (index % 5 - 2) * 4;
      context.globalAlpha = 0.08 + index % 4 * 0.025;
      context.lineWidth = index % 7 === 0 ? 2 : 1;
      context.beginPath();
      context.moveTo(start, 0);
      context.bezierCurveTo(start + bend, 72, start - bend, 178, start + bend * 0.4, canvas.height);
      context.stroke();
    }

    return setupTexture(THREE, new THREE.CanvasTexture(canvas), THREE.SRGBColorSpace, anisotropy);
  }

  function filterLegacyTexture(THREE, texture, filter, limit) {
    const image = texture.image;
    const width = image?.naturalWidth || image?.width;
    const height = image?.naturalHeight || image?.height;
    if (!width || !height) return texture;

    const scale = Math.min(1, limit / Math.max(width, height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    const context = canvas.getContext("2d");
    if (!context) return texture;

    context.filter = filter;
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const filtered = new THREE.CanvasTexture(canvas);
    texture.dispose();
    return filtered;
  }

  function createMaterials({ THREE, select, lowPowerDevice, compactScreen, anisotropy = 1, render }) {
    const names = Object.create(null);
    const materials = Object.create(null);
    const entries = new Map();
    const textureLoader = new THREE.TextureLoader();
    const legacyLimit = lowPowerDevice ? 768 : compactScreen ? 1024 : 1254;
    const allowDetailMaps = !lowPowerDevice && !compactScreen;
    let activeKey;

    for (const option of select.options) {
      const key = option.value;
      if (!key || entries.has(key)) continue;
      const colors = fallbackColors[key] || fallbackColors.oak;
      const map = fallbackTexture(THREE, colors, anisotropy);
      const finish = option.dataset.blenderFinish;
      const legacy = legacyTextures[key];
      names[key] = option.textContent.trim().toLocaleLowerCase("ru");
      materials[key] = new THREE.MeshStandardMaterial({
        color: map ? 0xffffff : colors[0],
        map,
        roughness: key === "walnut" ? 0.57 : 0.66
      });
      entries.set(key, {
        finish, legacy, surface: option.hasAttribute("data-blender-surface"),
        status: "idle", detailsStarted: false
      });
    }

    function loadDetailMaps(key, entry) {
      if (!allowDetailMaps || !entry.finish || !entry.surface || key !== activeKey || entry.detailsStarted) return;
      entry.detailsStarted = true;
      const material = materials[key];
      textureLoader.load(woodMapUrl(entry.finish, "normal"), (texture) => {
        material.normalMap = setupTexture(THREE, texture, THREE.NoColorSpace, anisotropy);
        material.normalScale.set(0.62, 0.62);
        material.needsUpdate = true;
        render();
      });
      textureLoader.load(woodMapUrl(entry.finish, "roughness"), (texture) => {
        material.roughnessMap = setupTexture(THREE, texture, THREE.NoColorSpace, anisotropy);
        // Three multiplies the roughness map's green channel by this value.
        material.roughness = 1;
        material.needsUpdate = true;
        render();
      });
    }

    function load(key) {
      const entry = entries.get(key);
      if (!entry || (!entry.finish && !entry.legacy)) return;
      activeKey = key;
      if (entry.status === "ready") {
        loadDetailMaps(key, entry);
        return;
      }
      if (entry.status === "loading") return;
      entry.status = "loading";

      const url = entry.finish ? woodMapUrl(entry.finish, "base-color")
        : new URL(`../images/materials/${entry.legacy[0]}`, moduleUrl).href;
      textureLoader.load(url, (sourceTexture) => {
        const material = materials[key];
        const fallback = material.map;
        const texture = entry.finish ? sourceTexture
          : filterLegacyTexture(THREE, sourceTexture, entry.legacy[1], legacyLimit);
        material.map = setupTexture(THREE, texture, THREE.SRGBColorSpace, anisotropy);
        material.color.set(0xffffff);
        material.needsUpdate = true;
        if (fallback) fallback.dispose();
        entry.status = "ready";
        render();
        loadDetailMaps(key, entry);
      }, undefined, () => {
        // Keep the drawn grain, and allow a later selection to retry the image.
        entry.status = "idle";
      });
    }

    return { names, materials, load };
  }

  window.StairWood = { createMaterials };
})();
