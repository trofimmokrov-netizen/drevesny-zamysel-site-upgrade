(() => {
  'use strict';

  const contacts = document.getElementById('mobileContactWidget');
  if (!contacts) return;

  const launcher = contacts.querySelector('summary');
  const status = contacts.querySelector('[role="status"]');
  const mobile = window.matchMedia('(max-width: 720px), (pointer: coarse) and (hover: none)');
  let openingChat = false;

  function showMobileMenu() {
    contacts.hidden = !mobile.matches;
    document.body.classList.toggle('has-mobile-contact-menu', mobile.matches);
    if (!mobile.matches) contacts.open = false;
  }

  function prepareRequest(topic) {
    window.setSiteLeadInterest?.(topic);
    window.loadBitrixLeadForm?.();
  }

  function openCallback() {
    try {
      const callback = window.b24form?.App?.get?.('b24-site-button-form-9');
      if (typeof callback?.show !== 'function') return false;
      return callback.show() !== false;
    } catch {
      return false;
    }
  }

  contacts.addEventListener('click', async event => {
    const link = event.target.closest('a');
    if (!link || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;

    if (link.hasAttribute('data-contact-callback')) {
      contacts.open = false;
      if (openCallback()) event.preventDefault();
      return;
    }

    if (!link.hasAttribute('data-contact-livechat') || typeof window.ensureSiteBitrixChat !== 'function') {
      contacts.open = false;
      return;
    }

    event.preventDefault();
    if (openingChat) return;
    openingChat = true;
    status.hidden = false;
    status.textContent = 'Подключаем онлайн-чат…';
    try {
      const chat = await window.ensureSiteBitrixChat();
      if (!contacts.open) return;
      if (typeof chat?.open === 'function') chat.open();
      else {
        prepareRequest(link.dataset.leadService);
        window.location.hash = link.hash;
      }
      contacts.open = false;
    } catch {
      if (contacts.open) status.textContent = 'Чат не загрузился. Воспользуйтесь мессенджером или закажите звонок.';
    } finally {
      openingChat = false;
      if (!contacts.open || status.textContent === 'Подключаем онлайн-чат…') status.hidden = true;
    }
  }, { capture: true });

  document.addEventListener('click', event => {
    if (contacts.open && !contacts.contains(event.target)) contacts.open = false;
  });
  contacts.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !contacts.open) return;
    event.preventDefault();
    contacts.open = false;
    launcher.focus();
  });
  contacts.addEventListener('toggle', () => {
    if (!contacts.open) status.hidden = true;
  });

  if (typeof mobile.addEventListener === 'function') mobile.addEventListener('change', showMobileMenu);
  else mobile.addListener(showMobileMenu);
  showMobileMenu();
})();
