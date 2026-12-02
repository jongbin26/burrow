(() => {
  const pad = (n) => String(n).padStart(2, '0');
  const FORWARD = ['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'];
  const BACKWARD = ['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'];
  const direction = (key) => (FORWARD.includes(key) ? 1 : BACKWARD.includes(key) ? -1 : 0);

  // 발표자 창: 발표 창(opener)과 postMessage로 상태·이동을 주고받음
  function runPresenter() {
    document.body.innerHTML = `
      <div class="pv">
        <header class="pv-bar">
          <b id="pv-count">–</b>
          <span class="pv-timer" id="pv-timer">00:00</span>
          <button type="button" id="pv-reset">타이머 초기화</button>
          <span class="pv-clock" id="pv-clock"></span>
          <span class="pv-help">이 창에서 ← → 로 넘김 · 발표 창은 F로 전체화면</span>
        </header>
        <section class="pv-cur"><div class="pv-frame"><iframe id="pv-cur" src="${location.pathname}?mode=mirror" title="현재 화면"></iframe></div></section>
        <aside class="pv-side">
          <p class="pv-label">대본</p>
          <div class="pv-notes" id="pv-notes"></div>
        </aside>
      </div>`;
    const $ = (id) => document.getElementById(id);
    const cur = $('pv-cur');
    const box = $('pv-notes');
    let state = null;
    let startedAt = null;

    // 대본이 길면 잘리지 않을 때까지 글자를 줄임
    const fitNotes = () => {
      let size = 22;
      box.style.fontSize = `${size}px`;
      while (box.scrollHeight > box.clientHeight && size > 11) box.style.fontSize = `${--size}px`;
    };
    const render = () => {
      if (!state) return;
      const stepInfo = state.steps ? ` · 단계 ${state.shown}/${state.steps}` : '';
      $('pv-count').textContent = `${pad(state.index + 1)} / ${pad(state.total)}${stepInfo}`;
      box.innerHTML = state.notes || '<p class="pv-empty">대본 없음</p>';
      fitNotes();
      cur.contentWindow?.postMessage({ type: 'deck-set', index: state.index, shown: state.shown }, '*');
    };
    const tick = () => {
      if (startedAt) {
        const sec = Math.floor((Date.now() - startedAt) / 1000);
        $('pv-timer').textContent = `${pad(Math.floor(sec / 60))}:${pad(sec % 60)}`;
      }
      $('pv-clock').textContent = new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' });
    };

    addEventListener('resize', fitNotes);
    cur.addEventListener('load', render);
    addEventListener('message', (e) => {
      if (e.source === window.opener && e.data?.type === 'deck-state') { state = e.data; render(); }
    });
    addEventListener('keydown', (e) => {
      const dir = direction(e.key);
      if (!dir) return;
      e.preventDefault();
      startedAt ??= Date.now();
      window.opener?.postMessage({ type: 'deck-nav', dir }, '*');
    });
    $('pv-reset').addEventListener('click', () => { startedAt = null; $('pv-timer').textContent = '00:00'; });
    tick();
    setInterval(tick, 1000);
    if (window.opener) window.opener.postMessage({ type: 'deck-request' }, '*');
    else box.innerHTML = '<p class="pv-empty">발표 화면에서 P를 눌러 이 창을 여세요</p>';
  }

  // 슬라이드·단계 이동. 현재 위치(index)만 상태로 들고 화면 갱신은 onChange에 맡김
  function createDeck(slides, onChange) {
    let index = 0;
    const frags = (slide) => [...slide.querySelectorAll('.frag')];
    const isShown = (f) => f.classList.contains('is-shown');

    // 제목만 보이는 단계에서 제목을 슬라이드 세로 가운데로 내림
    const setLift = (slide) => {
      const lift = slide.querySelector('.lift');
      if (!lift) return;
      const offset = 1080 / 2 - (lift.offsetTop + lift.offsetHeight / 2);
      lift.style.setProperty('--lift', frags(slide).some(isShown) ? '0px' : `${offset}px`);
    };
    // 단계형 슬라이드: 공개된 단계 수를 data-step으로 노출해 CSS가 장면을 바꿈
    const sync = (slide) => {
      setLift(slide);
      slide.querySelectorAll('.stepper').forEach((el) => {
        el.dataset.step = String(el.querySelectorAll('.frag.is-shown').length);
      });
    };
    const snapshot = () => {
      const list = frags(slides[index]);
      return { index, total: slides.length, steps: list.length, shown: list.filter(isShown).length };
    };

    const go = (next) => {
      next = Math.max(0, Math.min(slides.length - 1, next));
      frags(slides[next]).forEach((f) => f.classList.toggle('is-shown', next < index));
      sync(slides[next]);
      slides[index].classList.remove('is-active');
      index = next;
      slides[index].classList.add('is-active');
      onChange(snapshot(), slides[index]);
    };
    const step = (dir) => {
      const list = frags(slides[index]);
      const target = dir > 0 ? list.find((f) => !isShown(f)) : list.filter(isShown).at(-1);
      if (!target) return go(index + dir);
      target.classList.toggle('is-shown', dir > 0);
      sync(slides[index]);
      onChange(snapshot(), slides[index]);
    };
    // 미러(발표자 창 미리보기): 지정한 장·단계를 그대로 재현
    const setState = (i, shown) => {
      go(i);
      frags(slides[index]).forEach((f, k) => f.classList.toggle('is-shown', k < shown));
      sync(slides[index]);
    };
    return { go, step, setState, snapshot, last: () => slides.length - 1 };
  }

  function bindInput(deck, notes, openPresenter) {
    addEventListener('keydown', (e) => {
      const key = e.key.toLowerCase();
      const dir = direction(e.key);
      if (dir) { e.preventDefault(); deck.step(dir); }
      else if (key === 'p') openPresenter();
      else if (e.key === 'Home') deck.go(0);
      else if (e.key === 'End') deck.go(deck.last());
      else if (key === 'n') notes.classList.toggle('is-open');
      else if (key === 'f') document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
    });
    document.querySelector('.viewport').addEventListener('click', (e) => deck.step(e.clientX > innerWidth / 3 ? 1 : -1));
    let touchX = null;
    addEventListener('touchstart', (e) => { touchX = e.touches[0].clientX; }, { passive: true });
    addEventListener('touchend', (e) => {
      if (touchX === null) return;
      const dx = e.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 40) deck.step(dx < 0 ? 1 : -1);
      touchX = null;
    });
  }

  function runDeck(mode) {
    if (mode === 'mirror') document.documentElement.classList.add('mirror');
    document.documentElement.classList.add('js');
    const $ = (id) => document.getElementById(id);
    const stage = $('stage');
    const notes = $('notes');
    let presenterWin = null;

    const emit = (state, slide) => {
      if (!presenterWin || presenterWin.closed) return;
      presenterWin.postMessage({ type: 'deck-state', ...state, notes: slide.querySelector('.notes')?.innerHTML ?? '' }, '*');
    };
    const slides = [...document.querySelectorAll('.slide')];
    const deck = createDeck(slides, (state, slide) => {
      $('count').textContent = `${pad(state.index + 1)} / ${pad(state.total)}`;
      $('progress').style.transform = `scaleX(${state.total > 1 ? state.index / (state.total - 1) : 1})`;
      $('chrome').classList.toggle('is-hidden', state.index === 0);
      notes.innerHTML = slide.querySelector('.notes')?.innerHTML ?? '';
      history.replaceState(null, '', `#${state.index + 1}`);
      emit(state, slide);
    });

    addEventListener('message', (e) => {
      const msg = e.data;
      if (mode === 'mirror' && e.source === window.parent && msg?.type === 'deck-set') deck.setState(msg.index, msg.shown);
      else if (presenterWin && e.source === presenterWin && msg?.type === 'deck-nav') deck.step(msg.dir);
      else if (presenterWin && e.source === presenterWin && msg?.type === 'deck-request') emit(deck.snapshot(), slides[deck.snapshot().index]);
    });
    const fit = () => stage.style.setProperty('--s', Math.min(innerWidth / 1920, innerHeight / 1080));
    addEventListener('resize', fit);
    if (mode !== 'mirror') {
      bindInput(deck, notes, () => {
        presenterWin = window.open(`${location.pathname}?mode=presenter`, 'deck-presenter', 'width=1440,height=900');
      });
    }
    setTimeout(() => { $('hint').style.opacity = '0'; }, 4000);

    fit();
    const fromHash = parseInt(location.hash.slice(1), 10);
    requestAnimationFrame(() => deck.go(Number.isFinite(fromHash) ? fromHash - 1 : 0));
  }

  window.Prism?.highlightAll();
  const mode = new URLSearchParams(location.search).get('mode');
  if (mode === 'presenter') runPresenter();
  else runDeck(mode);
})();
