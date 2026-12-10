(() => {
  'use strict';

  const strip = document.getElementById('workshop-strip');
  if (!strip || !('IntersectionObserver' in window) || !window.matchMedia('(prefers-reduced-motion: no-preference)').matches) return;

  const observer = new IntersectionObserver(([entry]) => {
    if (entry.intersectionRatio < 0.6) return;
    strip.classList.add('workshop-strip--seen');
    observer.disconnect();
  }, { threshold: 0.6 });
  observer.observe(strip);
})();
