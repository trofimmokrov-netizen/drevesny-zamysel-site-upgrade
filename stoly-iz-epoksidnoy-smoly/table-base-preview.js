(() => {
  'use strict';

  const assetUrl = new URL('assets/models/table-bases.json?v=20261206', document.currentScript.src);
  const baseNames = ['Base_U', 'Base_X'];
  const width = 0.72;
  const height = 0.68;
  const thickness = 0.07;

  function validPart({ positions, normals, indices, surface }) {
    return Array.isArray(positions) && positions.length > 0 && positions.length % 3 === 0
      && positions.every(Number.isFinite)
      && Array.isArray(normals) && normals.length === positions.length && normals.every(Number.isFinite)
      && Array.isArray(indices) && indices.length > 0 && indices.length % 3 === 0
      && indices.every(index => Number.isInteger(index) && index >= 0 && index < positions.length / 3)
      && ['steel', 'foot'].includes(surface);
  }

  window.TableBasePreview = {
    create(onReady) {
      let requested = false;
      let shapes = {};

      async function load() {
        requested = true;
        try {
          const response = await fetch(assetUrl);
          if (!response.ok) return;
          const data = await response.json();
          shapes = Object.fromEntries(baseNames.flatMap(name => {
            const parts = data[name]?.parts;
            return Array.isArray(parts) && parts.length && parts.every(validPart) ? [[name, parts]] : [];
          }));
        } catch {
          return;
        }
        if (Object.keys(shapes).length) onReady();
      }

      function append(vertices, name, { x, span, top, profile, material }) {
        if (!requested) void load();
        const parts = shapes[name];
        if (!parts) return false;

        const sx = span / width;
        const sy = top / height;
        const sz = profile / thickness;
        for (const { positions, normals, indices, surface } of parts) {
          const materialIndex = surface === 'foot' ? 6 : material;
          for (const index of indices) {
            const i = index * 3;
            const nx = normals[i + 2] / sz;
            const ny = normals[i + 1] / sy;
            const nz = -normals[i] / sx;
            const length = Math.hypot(nx, ny, nz) || 1;

            // Blender's support spans local X. The table needs that span along Z.
            vertices.push(
              x + positions[i + 2] * sz,
              positions[i + 1] * sy,
              -positions[i] * sx,
              nx / length, ny / length, nz / length,
              0, 0, materialIndex,
            );
          }
        }
        return true;
      }

      return { append };
    },
  };
})();
