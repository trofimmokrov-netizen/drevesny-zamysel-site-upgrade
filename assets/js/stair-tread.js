(() => {
  "use strict";

  const assetUrl = new URL("../models/stairs/stair-tread.json?v=20261207", document.currentScript.src);

  async function load(THREE) {
    try {
      const response = await fetch(assetUrl);
      if (!response.ok) return null;
      const { positions, normals, uvs, indices, size } = await response.json();
      if (!Array.isArray(positions) || !positions.length || positions.length % 3 !== 0
        || !Array.isArray(normals) || normals.length !== positions.length
        || !Array.isArray(uvs) || uvs.length !== positions.length / 3 * 2
        || !Array.isArray(size) || size.length !== 3 || !size.every(value => Number.isFinite(value) && value > 0)
        || ![positions, normals, uvs].every(attribute => attribute.every(Number.isFinite))) return null;

      const vertexCount = positions.length / 3;
      if (!Array.isArray(indices) || !indices.length || indices.length % 3 !== 0
        || !indices.every(index => Number.isInteger(index) && index >= 0 && index < vertexCount)) return null;

      // The configurator uses image textures with Three's default flipY. glTF UVs use the opposite V origin.
      for (let index = 1; index < uvs.length; index += 2) uvs[index] = 1 - uvs[index];

      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      geometry.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
      geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
      geometry.setIndex(indices);
      geometry.computeBoundingBox();
      geometry.computeBoundingSphere();
      return { geometry, size };
    } catch {
      return null;
    }
  }

  window.StairTread = { load };
})();
