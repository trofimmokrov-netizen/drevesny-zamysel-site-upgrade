(() => {
  'use strict';

  let playing = null;
  const loadMessage = 'Загрузка видео…';

  function offerDownload(status, href) {
    const download = document.createElement('a');
    download.href = href;
    download.download = '';
    download.textContent = 'Скачать MP4';
    status.append(' ', download);
  }

  function pauseInline(video) {
    if (!video || document.pictureInPictureElement === video || video.webkitDisplayingFullscreen
      || (document.fullscreenElement || document.webkitFullscreenElement)?.contains(video)) return;
    video.pause();
  }

  const videoObserver = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting && target === playing) pauseInline(target);
    }
  }) : null;

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) pauseInline(playing);
  });

  for (const disclosure of document.querySelectorAll('details.studio-films')) {
    disclosure.addEventListener('toggle', () => {
      if (!disclosure.open && playing && disclosure.contains(playing)) playing.pause();
    });
  }

  for (const preview of document.querySelectorAll('.studio-clip__preview')) {
    preview.addEventListener('click', event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const video = document.createElement('video');
      const figure = preview.closest('.studio-clip');
      const status = figure.querySelector('.studio-clip__status');

      event.preventDefault();
      if (!video.canPlayType('video/mp4')) {
        status.textContent = 'Этот браузер не воспроизводит MP4.';
        offerDownload(status, preview.href);
        return;
      }

      const screen = preview.closest('.studio-clip__screen');
      const poster = preview.querySelector('img');

      playing?.pause();
      video.controls = true;
      video.playsInline = true;
      video.preload = 'none';
      video.poster = poster.currentSrc || poster.src;
      video.setAttribute('aria-label', preview.getAttribute('aria-label'));

      function setLoading(active) {
        figure.classList.toggle('studio-clip--loading', active);
        if (active) {
          screen.setAttribute('aria-busy', 'true');
          if (status.textContent !== loadMessage) status.textContent = loadMessage;
        } else {
          screen.removeAttribute('aria-busy');
          if (status.textContent === loadMessage) status.textContent = '';
        }
      }

      video.addEventListener('play', () => {
        if (playing && playing !== video) playing.pause();
        playing = video;
        if (video.readyState < 3) setLoading(true);
      });
      video.addEventListener('waiting', () => {
        if (!video.paused) setLoading(true);
      });
      for (const eventName of ['canplay', 'playing', 'pause', 'ended']) {
        video.addEventListener(eventName, () => setLoading(false));
      }
      video.addEventListener('error', () => {
        if (playing === video) playing = null;
        videoObserver?.unobserve(video);
        setLoading(false);
        preview.hidden = false;
        if (document.activeElement === video) preview.focus({ preventScroll: true });
        video.remove();
        status.textContent = 'Видео не загрузилось. Нажмите на обложку, чтобы повторить.';
        if (video.error?.code === MediaError.MEDIA_ERR_DECODE || video.error?.code === MediaError.MEDIA_ERR_SRC_NOT_SUPPORTED) {
          offerDownload(status, preview.href);
        }
      }, { once: true });

      preview.after(video);
      preview.hidden = true;
      setLoading(true);
      playing = video;
      videoObserver?.observe(video);
      video.src = preview.href;
      video.focus({ preventScroll: true });
      video.play().catch(() => setLoading(false));
    });
  }
})();
