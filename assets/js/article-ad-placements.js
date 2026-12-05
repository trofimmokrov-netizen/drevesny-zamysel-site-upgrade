(() => {
  const article = document.querySelector('.article-page .article-body');
  if (!article || !('IntersectionObserver' in window)) return;

  const sections = Array.from(article.querySelectorAll(':scope > .article-section'));
  const midpoint = Math.max(1, Math.floor(sections.length / 2));
  const trigger = sections[midpoint] || document.querySelector('.article-site-footer');
  if (!trigger) return;

  const adsObserver = new IntersectionObserver((entries, observer) => {
    if (!entries.some(entry => entry.isIntersecting)) return;
    observer.disconnect();

    // Exclusions apply to placements within the page. Overlay types are set by RSYA.
    sections.slice(0, midpoint).forEach(section => section.setAttribute('data-ap-blacklist', ''));
    window.APBlackList = [
      '.article-back', '.article-breadcrumbs', '.article-header', '.article-cover',
      '.article-summary', '.article-toc', '.article-checklist', '.article-faq',
      '.article-aside', '.article-related', '.article-site-footer',
      '.article-body figure', '.cladding-gallery', '.article-media-grid',
      '.cookie-consent-banner', '.cookie-consent-preferences', 'nav', 'footer'
    ];

    window.yaContextCb = window.yaContextCb || [];
    const context = document.createElement('script');
    context.src = 'https://yandex.ru/ads/system/context.js';
    context.async = true;
    context.addEventListener('load', () => {
      const placement = document.createElement('script');
      placement.dataset.pageId = '20493239';
      placement.src = 'https://yandex.ru/ads/system/ap-loader.js';
      placement.async = true;
      document.head.append(placement);
    }, { once: true });
    document.head.append(context);
  });

  adsObserver.observe(trigger);
})();
