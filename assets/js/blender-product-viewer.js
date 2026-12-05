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
      viewingCamera.position.copy(center).add(new THREE.Vector3(2.45, 1.9, 2.55).normalize().multiplyScalar(radius * 3.75));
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
            wood.set(material, material.color.clone());
          }
        }
      });
      const woodChoice = preview.querySelector('[data-blender-wood]');
      woodChoice.value = 'walnut';
      woodChoice.disabled = wood.size === 0;
      woodChoice.addEventListener('change', () => {
        for (const [material, original] of wood) {
          material.color.copy(original);
          if (woodChoice.value === 'golden') material.color.multiply(new THREE.Color(1.22, 1.12, 0.89));
          if (woodChoice.value === 'smoked') material.color.multiply(new THREE.Color(0.61, 0.56, 0.52));
        }
        draw();
      }, { signal: listeners.signal });

      controlsPanel.addEventListener('click', event => {
        const movement = event.target.closest('button[data-blender-move]')?.dataset.blenderMove;
        if (!movement) return;
        if (movement === 'reset') {
          orbit.reset();
          return;
        }
        const offset = viewingCamera.position.clone().sub(center);
        const angle = movement === 'left' ? -Math.PI / 8 : Math.PI / 8;
        offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), angle);
        viewingCamera.position.copy(center).add(offset);
        orbit.update();
      }, { signal: listeners.signal });

      const fallback = () => {
        listeners.abort();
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
      start.disabled = false;
      status.textContent = '3D-просмотр недоступен. Можно рассмотреть стол на визуализации.';
      console.warn('Product model could not be opened', error);
    }
  }
}
