(() => {
  const consentKey = 'site_cookie_choice';
  const currentScript = document.currentScript;
  const siteRoot = currentScript ? new URL('../..', currentScript.src) : new URL('./', location.href);
  const policyUrl = new URL('privacy.html', siteRoot).href;
  const analyticsOnly = currentScript?.dataset.services === 'analytics';
  const articleAd = currentScript?.dataset.services === 'analytics-and-ad';
  const articleFooter = document.querySelector('.article-site-footer');
  const serviceCopy = analyticsOnly
    ? 'Яндекс Метрика и Вебвизор включаются только после вашего разрешения. Если отклонить, статистика останется выключенной. Выбор можно изменить в настройках ниже.'
    : 'Яндекс Метрика (статистика и Вебвизор) и автоматическая загрузка чата включаются после разрешения. Выбор можно изменить в настройках внизу страницы. Согласие на обработку данных оформляется отдельно в форме заявки.';
  let choice = '';

  try { choice = localStorage.getItem(consentKey) || ''; } catch (_) { /* Keep consent controls usable if storage is blocked. */ }

  let banner = document.getElementById('cookieBanner');
  if (!banner) {
    banner = document.createElement('section');
    banner.className = 'cookie-consent-banner';
    banner.id = 'cookieBanner';
    banner.setAttribute('role', 'region');
    banner.setAttribute('aria-live', 'polite');
    const title = articleFooter && !articleAd ? 'Настройки аналитики' : 'Настройки cookie и внешних сервисов';
    const description = articleAd
      ? 'После разрешения включатся Яндекс Метрика с Вебвизором и один рекламный блок Яндекса в этой статье. Выбор можно изменить в этом разделе.'
      : articleFooter
      ? 'Разрешите Яндекс Метрику и Вебвизор, чтобы помочь нам понять, как пользуются сайтом. Выбор можно изменить в этом разделе.'
      : `${serviceCopy} <a class="cookie-consent-banner__policy" href="${policyUrl}">Политика обработки данных</a>.`;
    const rejectLabel = articleFooter ? 'Только необходимые' : 'Отклонить необязательные';
    const acceptLabel = articleFooter && !articleAd ? 'Разрешить аналитику' : 'Разрешить сервисы';
    banner.setAttribute('aria-label', title);
    banner.innerHTML = `<div><strong class="cookie-consent-banner__title">${title}</strong><span>${description}</span></div><div class="cookie-consent-banner__actions"><button class="cookie-consent-banner__button cookie-consent-banner__button--reject" id="cookieRejectButton" type="button">${rejectLabel}</button><button class="cookie-consent-banner__button" id="cookieAcceptButton" type="button">${acceptLabel}</button></div>`;
    (articleFooter || document.body).append(banner);
  }

  let settingsButton = document.getElementById('cookieSettingsButton');
  if (!settingsButton) {
    const footer = document.querySelector('body > footer') || document.querySelector('footer');
    const host = footer || document.querySelector('.article-shell') || document.querySelector('main') || document.body;
    const wrapper = document.createElement('p');
    wrapper.className = `cookie-consent-preferences cookie-consent-preferences--${footer ? 'footer' : 'standalone'}`;
    settingsButton = document.createElement('button');
    settingsButton.className = 'cookie-consent-preferences__button';
    settingsButton.id = 'cookieSettingsButton';
    settingsButton.type = 'button';
    settingsButton.textContent = 'Настройки cookie';
    wrapper.append(settingsButton);
    host.append(wrapper);
  }
  settingsButton.setAttribute('aria-controls', banner.id);
  settingsButton.setAttribute('aria-expanded', String(banner.classList.contains('is-visible')));
  let openedFromSettings = false;

  const showBanner = () => {
    banner.classList.add('is-visible');
    document.body.classList.add('cookie-banner-visible');
    settingsButton.setAttribute('aria-expanded', 'true');
  };
  const hideBanner = () => {
    banner.classList.remove('is-visible');
    document.body.classList.remove('cookie-banner-visible');
    settingsButton.setAttribute('aria-expanded', 'false');
    if (openedFromSettings) {
      openedFromSettings = false;
      settingsButton.focus({ preventScroll: true });
    }
  };
  if (!['accepted', 'rejected'].includes(choice)) showBanner();

  function saveChoice(nextChoice) {
    const previousChoice = choice;
    choice = nextChoice;
    try { localStorage.setItem(consentKey, nextChoice); } catch (_) { /* The banner can still be dismissed for this visit. */ }
    hideBanner();
    if (nextChoice === 'accepted') {
      window.enableOptionalSiteServices?.();
      window.enableYandexMetrika?.();
    } else if (previousChoice === 'accepted') {
      location.reload();
    }
  }

  banner.querySelector('#cookieAcceptButton')?.addEventListener('click', () => saveChoice('accepted'));
  banner.querySelector('#cookieRejectButton')?.addEventListener('click', () => saveChoice('rejected'));
  if (articleFooter) {
    banner.addEventListener('keydown', event => {
      if (event.key !== 'Escape' || !openedFromSettings) return;
      event.preventDefault();
      hideBanner();
    });
  }
  settingsButton.addEventListener('click', () => {
    if (articleFooter && openedFromSettings) {
      hideBanner();
      return;
    }
    openedFromSettings = true;
    showBanner();
    if (getComputedStyle(banner).position !== 'fixed') banner.scrollIntoView({ block: 'nearest' });
    banner.querySelector('#cookieRejectButton')?.focus({ preventScroll: true });
  });
  settingsButton.hidden = false;
})();
