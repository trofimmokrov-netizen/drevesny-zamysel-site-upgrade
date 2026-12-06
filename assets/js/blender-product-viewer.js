const preview = document.querySelector('[data-blender-viewer]');

if (preview) {
  const start = preview.querySelector('[data-blender-start]');
  const poster = preview.querySelector('[data-blender-poster]');
  const target = preview.querySelector('[data-blender-stage]');
  const controlsPanel = preview.querySelector('[data-blender-controls]');
  const status = preview.querySelector('[data-blender-status]');
  start.hidden = false;
  start.addEventListener('click', openViewer);

  async function openViewer() {
    start.disabled = true;
    status.textContent = 'Загружаем 3D-модель…';
    const listeners = new AbortController();
    let renderer;
    try {
      const canvas = document.createElement('canvas');
      const attributes = { antialias: true, alpha: false };
      const context = canvas.getContext('webgl2', attributes) || canvas.getContext('webgl', attributes);
      if (!context) throw new Error('WebGL is unavailable');
      const [{ default: THREE }, { GLTFLoader }, { OrbitControls }] = await Promise.all([
        import('../vendor/three-r159/three-global.js'),
        import('../vendor/three-r159/GLTFLoader.js'),
        import('../vendor/three-r159/OrbitControls.js')
      ]);
      renderer = new THREE.WebGLRenderer({ canvas, context });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.65));
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.22;

      const { scene: model } = await new GLTFLoader().loadAsync(preview.dataset.blenderViewer);
      const scene = new THREE.Scene();
      scene.background = new THREE.Color('#342c27');
      scene.add(model, new THREE.HemisphereLight('#fff0dd', '#5a586a', 1.55));
      const key = new THREE.DirectionalLight('#fff3e7', 2.45);
      key.position.set(1.7, 3.2, 1.3);
      const rim = new THREE.DirectionalLight('#e2e8ff', 1.2);
      rim.position.set(-2.2, 1.8, -1.5);
      scene.add(key, rim);

      const bounds = new THREE.Box3().setFromObject(model);
      const center = bounds.getCenter(new THREE.Vector3());
      const radius = bounds.getBoundingSphere(new THREE.Sphere()).radius;
      if (!Number.isFinite(radius) || radius <= 0) throw new Error('Empty model');
      const viewingCamera = new THREE.PerspectiveCamera(36, 1, 0.025, radius * 24);
      viewingCamera.position.copy(center).add(new THREE.Vector3(2.45, 1.9, 2.55).normalize().multiplyScalar(radius * 2.95));
      canvas.setAttribute('role', 'img');
      canvas.setAttribute('aria-label', 'Интерактивная модель стола из дерева и эпоксидной смолы');
      target.replaceChildren(canvas);

      const orbit = new OrbitControls(viewingCamera, canvas);
      orbit.target.copy(center);
      orbit.maxPolarAngle = Math.PI * 0.49;
      orbit.minDistance = radius * 1.55;
      orbit.maxDistance = radius * 7;
      orbit.enablePan = false;
      orbit.update();
      orbit.saveState();

      const draw = () => renderer.render(scene, viewingCamera);
      orbit.addEventListener('change', draw);
      const resize = () => {
        const { width, height } = target.getBoundingClientRect();
        if (!width || !height) return;
        viewingCamera.aspect = width / height;
        viewingCamera.updateProjectionMatrix();
        renderer.setSize(width, height, false);
        draw();
      };

      const wood = new Map();
      model.traverse(object => {
        if (!object.isMesh) return;
        const surfaces = Array.isArray(object.material) ? object.material : [object.material];
        for (const material of surfaces) {
          if (material?.name.startsWith('Wood') && !wood.has(material)) {
            wood.set(material, material.map);
          }
        }
      });
      const woodChoice = preview.querySelector('[data-blender-wood]');
      woodChoice.value = 'walnut';
      woodChoice.disabled = wood.size === 0;
      const grainCache = new Map();
      const textureLoader = new THREE.TextureLoader();
      let activeFinish = 'walnut';
      woodChoice.addEventListener('change', async () => {
        const choice = woodChoice.value;
        const grainUrl = woodChoice.selectedOptions[0].dataset.texture;
        woodChoice.disabled = true;
        try {
          let grain = grainCache.get(choice);
          if (grainUrl && !grain) {
            grain = await textureLoader.loadAsync(new URL(grainUrl, document.baseURI).href);
            if (listeners.signal.aborted) {
              grain.dispose();
              return;
            }
            grain.colorSpace = THREE.SRGBColorSpace;
            grain.flipY = false;
            grain.wrapS = grain.wrapT = THREE.RepeatWrapping;
            grainCache.set(choice, grain);
          }
          for (const [material, original] of wood) {
            material.map = grain ?? original;
            material.needsUpdate = true;
          }
          activeFinish = choice;
          draw();
        } catch (error) {
          woodChoice.value = activeFinish;
          status.textContent = 'Не удалось загрузить текстуру. Показана прежняя отделка.';
          console.warn('Wood texture could not be opened', error);
        } finally {
          woodChoice.disabled = false;
        }
      }, { signal: listeners.signal });

      controlsPanel.addEventListener('click', event => {
        const movement = event.target.closest('button[data-blender-move]')?.dataset.blenderMove;
        if (!movement) return;
        if (movement === 'reset') {
          orbit.reset();
          return;
        }
        const offset = viewingCamera.position.clone().sub(center);
        if (movement === 'closer' || movement === 'farther') {
          const factor = movement === 'closer' ? 0.83 : 1.2;
          offset.setLength(THREE.MathUtils.clamp(offset.length() * factor, orbit.minDistance, orbit.maxDistance));
        } else {
          const angle = movement === 'left' ? -Math.PI / 8 : Math.PI / 8;
          offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), angle);
        }
        viewingCamera.position.copy(center).add(offset);
        orbit.update();
      }, { signal: listeners.signal });

      const fallback = () => {
        listeners.abort();
        for (const texture of grainCache.values()) texture.dispose();
        renderer.dispose();
        target.hidden = true;
        controlsPanel.hidden = true;
        poster.hidden = false;
        start.hidden = false;
        start.disabled = false;
        status.textContent = '3D-просмотр недоступен. Можно рассмотреть стол на визуализации.';
      };
      canvas.addEventListener('webglcontextlost', event => {
        event.preventDefault();
        observer.disconnect();
        orbit.dispose();
        fallback();
      }, { once: true });

      target.hidden = false;
      controlsPanel.hidden = false;
      poster.hidden = true;
      start.hidden = true;
      status.textContent = 'Поворачивайте модель пальцем или мышью. Для приближения используйте жест двумя пальцами или колёсико.';
      const observer = new ResizeObserver(resize);
      observer.observe(target);
      resize();
      controlsPanel.querySelector('button').focus({ preventScroll: true });
    } catch (error) {
      listeners.abort();
      renderer?.dispose();
      target.hidden = true;
      controlsPanel.hidden = true;
      poster.hidden = false;
      start.hidden = false;
      start.disabled = false;
      status.textContent = '3D-просмотр недоступен. Можно рассмотреть стол на визуализации.';
      console.warn('Product model could not be opened', error);
    }
  }
}
