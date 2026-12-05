(() => {
  'use strict';

  const counterId = 110344922;
  const consentKey = 'site_cookie_choice';
  const siteRoot = new URL('../../', document.currentScript.src);
  const homePaths = [siteRoot.pathname, new URL('index.html', siteRoot).pathname];
  const configuratorPaths = [
    'constructor.html',
    'stoly-iz-epoksidnoy-smoly/configure.html',
    'stoly-iz-epoksidnoy-smoly/showroom.html'
  ].map(path => new URL(path, siteRoot).pathname);

  function reachGoal(goal) {
    try {
      if (window.localStorage.getItem(consentKey) !== 'accepted') return;
    } catch (_) {
      return;
    }

    if (typeof window.ym === 'function') {
      window.ym(counterId, 'reachGoal', goal);
    }
  }

  document.addEventListener('click', (event) => {
    const control = event.target.closest?.('a, button');
    if (!control) return;
    const destination = control.matches('a[href]') ? new URL(control.href, location.href) : null;
    const isInternal = destination?.origin === siteRoot.origin
      && destination.protocol === siteRoot.protocol;

    if (control.matches('a[href^="tel:"]')) {
      reachGoal('phone_click');
      return;
    }

    if (destination?.origin === 'https://yandex.ru'
      && destination.pathname === '/maps/'
      && destination.searchParams.has('rtext')) {
      reachGoal('yandex_route_open');
      return;
    }

    // Only the quote CTA opens the estimate form; the sibling portfolio CTA
    // shares `.btn-card` but is not a request for a quote.
    if (control.matches('[data-product-contact], button.btn-card[onclick*="openForm"]')) {
      reachGoal('estimate_form_open');
      return;
    }

    if (control.matches('[data-chat-interest], [data-training-cta], [data-partnership-cta]')) {
      const interest = control.dataset.chatInterest || '';
      if (control.dataset.partnershipCta === 'franchise' || /франшиз/i.test(interest)) reachGoal('franchise_request_open');
      else if (control.hasAttribute('data-partnership-cta') || /партнёр|партнер|регион/i.test(interest)) reachGoal('partnership_request_open');
      else if (control.hasAttribute('data-training-cta') || /обучен/i.test(interest)) reachGoal('training_request_open');
      return;
    }

    if (isInternal && configuratorPaths.includes(destination.pathname)) {
      reachGoal('configurator_open');
      return;
    }

    const opensRequestForm = isInternal && homePaths.includes(destination.pathname)
      && destination.hash === '#request-form';
    const isProjectLink = (opensRequestForm || control.matches('a[href="#contact"]'))
      && !control.closest('.site-header, .mobile-menu nav');
    if (control.matches('[data-electrical-contact], [data-project-contact]') || isProjectLink) {
      reachGoal('project_request_open');
    }
  });

  // This is a prepared handoff, not a confirmed Bitrix lead: the visitor
  // still has to send the copied message in the chat.
  window.addEventListener('site:request-handoff-prepared', (event) => {
    const interest = event.detail?.interest || '';
    if (/франшиз/i.test(interest)) reachGoal('franchise_request_prepared');
    else if (/партнёр|партнер|регион/i.test(interest)) reachGoal('partnership_request_prepared');
    else if (/обучен/i.test(interest)) reachGoal('training_request_prepared');
  });
})();
