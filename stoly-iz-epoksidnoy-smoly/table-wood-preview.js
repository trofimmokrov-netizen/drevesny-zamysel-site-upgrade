(() => {
  "use strict";

  const folder = new URL("../assets/images/blender/wood/",
    document.currentScript?.src || document.baseURI);
  const files = new Map([
    ["Светлый дуб", "natural-oak-base-color.webp"],
    ["Тёплый орех", "american-walnut-base-color.webp"],
    ["Тёмный морёный", "smoked-oak-base-color.webp"],
    ["Американский белый дуб", "american-white-oak-base-color.webp"],
    ["Сахарный клён", "hard-maple-base-color.webp"],
  ]);

  function create(onReady) {
    const textures = new Map();

    function load(finish, file) {
      const image = new Image();
      const texture = { image, state: "pending" };
      textures.set(finish, texture);
      image.decoding = "async";

      function fail() {
        texture.state = "failed";
      }

      function ready() {
        if (texture.state !== "pending") return;
        if (!image.naturalWidth || !image.naturalHeight) {
          fail();
          return;
        }
        texture.state = "ready";
        onReady?.(finish);
      }

      image.onerror = fail;
      image.onload = () => {
        if (typeof image.decode === "function") image.decode().then(ready, fail);
        else ready();
      };
      image.src = new URL(file, folder).href;
      return texture;
    }

    function paint(ctx, width, height, finish) {
      const file = files.get(finish);
      if (!file || width <= 0 || height <= 0) return false;
      const texture = textures.get(finish) || load(finish, file);
      if (texture.state !== "ready") return false;

      // The Blender grain runs along Y. The tabletop's long side uses X.
      ctx.save();
      ctx.translate(0, height);
      ctx.rotate(-Math.PI / 2);
      ctx.drawImage(texture.image, 0, 0, height, width);
      ctx.restore();
      return true;
    }

    return { paint };
  }

  window.TableWoodPreview = { create };
})();
