(() => {
  'use strict';

  const blockId = 'R-A-20493239-12';
  const slot = document.getElementById(`yandex_rtb_${blockId}`);
  if (!slot || window.self !== window.top || window.TelegramWebviewProxy || window.webkit?.messageHandlers?.performAction
    || window.Telegram?.WebApp?.initData || /(?:^|[#&])tgWebAppData=/.test(location.hash)) return;

  let started = false;

  function loadAd() {
    window.yaContextCb = window.yaContextCb || [];
    window.yaContextCb.push(() => {
      window.Ya.Context.AdvManager.render({
        blockId,
        renderTo: slot.id,
        onError: ({ type }) => { if (type === 'error') slot.remove(); },
        onRender: () => {
          slot.removeAttribute('aria-hidden');
          slot.classList.add('article-inline-ad--filled');
        },
      });
    });

    const sdk = document.createElement('script');
    sdk.src = 'https://yandex.ru/ads/system/context.js';
    sdk.async = true;
    sdk.addEventListener('error', () => slot.remove(), { once: true });
    document.head.append(sdk);
  }

  function enableArticleAd() {
    if (started) return;
    started = true;
    if (!('IntersectionObserver' in window)) {
      loadAd();
      return;
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      loadAd();
    }, { rootMargin: '160px' });
    observer.observe(slot);
  }

  const enableExistingServices = window.enableOptionalSiteServices;
  window.enableOptionalSiteServices = () => {
    enableExistingServices?.();
    enableArticleAd();
  };
  try {
    if (localStorage.getItem('site_cookie_choice') === 'accepted') enableArticleAd();
  } catch { /* The visitor can still allow services for the current page. */ }
})();
