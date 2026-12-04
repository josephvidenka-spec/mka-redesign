/* Mark Kamin & Associates — site interactions */
(function () {
  'use strict';
  var doc = document, body = doc.body;
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------------- First-visit intro ---------------- */
  function startPage() {
    requestAnimationFrame(function () { body.classList.add('ready'); doc.dispatchEvent(new Event('mka:ready')); });
  }
  var intro = doc.querySelector('.intro');
  var seen = false;
  try { seen = sessionStorage.getItem('mka-intro') === '1'; } catch (e) {}
  if (intro && !seen && !reduced) {
    var done = false;
    var finish = function () {
      if (done) return; done = true;
      try { sessionStorage.setItem('mka-intro', '1'); } catch (e) {}
      intro.classList.add('is-leaving');
      setTimeout(startPage, 380);
      setTimeout(function () { intro.classList.add('is-gone'); }, 1200);
    };
    intro.addEventListener('click', finish);
    doc.addEventListener('keydown', function k(e) { if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ') { finish(); doc.removeEventListener('keydown', k); } });
    setTimeout(finish, 2500);
  } else {
    if (intro) intro.classList.add('is-gone');
    startPage();
  }

  /* ---------------- Hero headline word split ---------------- */
  doc.querySelectorAll('[data-split]').forEach(function (h) {
    var i = 0;
    var walk = function (node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (n) {
        if (n.nodeType === 3) {
          var frag = doc.createDocumentFragment();
          n.textContent.split(/(\s+)/).forEach(function (part) {
            if (!part) return;
            if (/^\s+$/.test(part)) { frag.appendChild(doc.createTextNode(' ')); return; }
            var w = doc.createElement('span'); w.className = 'w';
            var s = doc.createElement('span'); s.textContent = part;
            s.style.transitionDelay = (0.15 + i++ * 0.07) + 's';
            w.appendChild(s); frag.appendChild(w);
          });
          n.parentNode.replaceChild(frag, n);
        } else if (n.nodeType === 1) { walk(n); }
      });
    };
    walk(h);
  });
  doc.querySelectorAll('[data-hero]').forEach(function (el) {
    el.style.transitionDelay = (parseFloat(el.getAttribute('data-hero')) || 0) + 's';
  });

  /* floating diamond particles in hero */
  var facets = doc.querySelector('.hero__facets');
  if (facets && !reduced) {
    for (var f = 0; f < 22; f++) {
      var sp = doc.createElement('span');
      var sc = 0.5 + Math.random() * 1.1;
      sp.style.left = (Math.random() * 100) + '%';
      sp.style.top = (35 + Math.random() * 60) + '%';
      sp.style.transform = 'scale(' + sc + ')';
      sp.style.animationDelay = (-Math.random() * 9) + 's';
      sp.style.animationDuration = (7 + Math.random() * 7) + 's';
      facets.appendChild(sp);
    }
  }

  /* ---------------- Nav ---------------- */
  var nav = doc.querySelector('.nav');
  if (nav) {
    var onScroll = function () {
      nav.classList.toggle('is-scrolled', window.scrollY > 20);
      var tt = doc.querySelector('.totop'); if (tt) tt.classList.toggle('show', window.scrollY > 900);
    };
    window.addEventListener('scroll', onScroll, { passive: true }); onScroll();
    var burger = nav.querySelector('.nav__burger');
    if (burger) burger.addEventListener('click', function () {
      var open = nav.classList.toggle('menu-open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    nav.querySelectorAll('.nav__item > button.nav__link').forEach(function (b) {
      b.addEventListener('click', function () {
        var item = b.parentNode, open = !item.classList.contains('open');
        nav.querySelectorAll('.nav__item.open').forEach(function (o) { o.classList.remove('open'); o.firstElementChild.setAttribute('aria-expanded', 'false'); });
        item.classList.toggle('open', open); b.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    });
    doc.addEventListener('click', function (e) { if (!nav.contains(e.target)) nav.querySelectorAll('.nav__item.open').forEach(function (o) { o.classList.remove('open'); }); });
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape') { nav.querySelectorAll('.nav__item.open').forEach(function (o) { o.classList.remove('open'); }); nav.classList.remove('menu-open'); } });
  }
  var totop = doc.querySelector('.totop');
  if (totop) totop.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' }); });

  /* ---------------- Reveal on scroll + counters ---------------- */
  function countUp(el) {
    var to = parseFloat(el.getAttribute('data-to')), dec = (el.getAttribute('data-to').split('.')[1] || '').length;
    var pre = el.getAttribute('data-prefix') || '', suf = el.getAttribute('data-suffix') || '';
    if (reduced) { el.textContent = pre + to.toFixed(dec) + suf; return; }
    var t0 = null, dur = 1800;
    var step = function (t) {
      if (!t0) t0 = t; var p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 4);
      el.textContent = pre + (to * e).toFixed(dec) + suf;
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target; el.classList.add('in');
        el.querySelectorAll('[data-to]').forEach(countUp);
        if (el.hasAttribute('data-to')) countUp(el);
        io.unobserve(el);
      });
    }, { threshold: 0.15, rootMargin: '0px 0px -40px 0px' });
    doc.querySelectorAll('[data-reveal], .stats, .globe').forEach(function (el, idx) {
      var d = el.getAttribute('data-delay'); if (d) el.style.transitionDelay = d + 's';
      io.observe(el);
    });
  } else {
    doc.querySelectorAll('[data-reveal]').forEach(function (el) { el.classList.add('in'); });
    doc.querySelectorAll('[data-to]').forEach(countUp);
  }

  /* ---------------- Testimonial slider ---------------- */
  doc.querySelectorAll('.slider').forEach(function (sl) {
    var track = sl.querySelector('.slider__track'), slides = track.children, n = slides.length, i = 0;
    var dots = sl.querySelector('.slider__dots'), timer;
    for (var k = 0; k < n; k++) {
      var b = doc.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', 'Show testimonial ' + (k + 1));
      (function (k) { b.addEventListener('click', function () { go(k); restart(); }); })(k);
      dots.appendChild(b);
    }
    function go(k) {
      i = (k + n) % n; track.style.transform = 'translateX(' + (-100 * i) + '%)';
      Array.prototype.forEach.call(dots.children, function (d, j) { d.setAttribute('aria-current', j === i ? 'true' : 'false'); });
      Array.prototype.forEach.call(slides, function (s, j) { s.setAttribute('aria-hidden', j === i ? 'false' : 'true'); });
    }
    function restart() { clearInterval(timer); if (!reduced) timer = setInterval(function () { go(i + 1); }, 7000); }
    sl.querySelector('[data-prev]').addEventListener('click', function () { go(i - 1); restart(); });
    sl.querySelector('[data-next]').addEventListener('click', function () { go(i + 1); restart(); });
    sl.addEventListener('mouseenter', function () { clearInterval(timer); });
    sl.addEventListener('mouseleave', restart);
    var sx = null;
    track.addEventListener('touchstart', function (e) { sx = e.touches[0].clientX; }, { passive: true });
    track.addEventListener('touchend', function (e) { if (sx === null) return; var dx = e.changedTouches[0].clientX - sx; if (Math.abs(dx) > 40) { go(i + (dx < 0 ? 1 : -1)); restart(); } sx = null; });
    go(0); restart();
  });

  /* ---------------- Brand film (kinetic captions) ---------------- */
  var film = doc.querySelector('.film');
  if (film) {
    var scenes = Array.prototype.slice.call(film.querySelectorAll('.scene'));
    var cap = film.querySelector('.film__caption');
    var bar = film.querySelector('.film__bar i');
    var time = film.querySelector('.film__time');
    var playBtn = film.querySelector('[data-film-toggle]');
    var big = film.querySelector('.film__big');
    var timeline = [], total = 0;
    scenes.forEach(function (s) {
      var dur = parseInt(s.getAttribute('data-dur'), 10) || 4000;
      var caps = []; try { caps = JSON.parse(s.getAttribute('data-caps') || '[]'); } catch (e) {}
      timeline.push({ el: s, start: total, dur: dur, caps: caps }); total += dur;
    });
    var t = 0, playing = false, last = null, curScene = -1, curCap = '', raf;
    var fmt = function (ms) { var s = Math.floor(ms / 1000); return Math.floor(s / 60) + ':' + ('0' + (s % 60)).slice(-2); };
    var icons = {
      pause: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>',
      play: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15a1 1 0 0 0 1.5.86l12-7.5a1 1 0 0 0 0-1.72l-12-7.5A1 1 0 0 0 7 4.5z"/></svg>'
    };
    function setCaption(text) {
      if (text === curCap) return; curCap = text;
      cap.classList.add('out');
      setTimeout(function () {
        cap.classList.remove('out'); cap.innerHTML = '';
        if (!text) return;
        text.split(' ').forEach(function (w, j) {
          var sp = doc.createElement('span'); sp.textContent = w; cap.appendChild(sp);
          setTimeout(function () { sp.classList.add('in'); }, 60 + j * 170);
        });
      }, curCap === text && cap.children.length ? 250 : 220);
    }
    function render() {
      var idx = 0;
      for (var k = 0; k < timeline.length; k++) if (t >= timeline[k].start) idx = k;
      var sc = timeline[idx];
      if (idx !== curScene) {
        timeline.forEach(function (x, j) { x.el.classList.toggle('on', j === idx); });
        // stagger in grid tiles / logos
        sc.el.querySelectorAll('.scene__grid div, .scene__logos div').forEach(function (d, j) {
          d.style.transitionDelay = (j * 0.06) + 's';
          d.classList.remove('lit');
          if (d.parentNode.classList.contains('scene__grid')) setTimeout(function () { d.classList.add('lit'); }, 900 + j * 90);
        });
        sc.el.querySelectorAll('[data-to]').forEach(countUp);
        curScene = idx;
      }
      var local = t - sc.start, text = '';
      if (sc.caps.length) {
        var per = sc.dur / sc.caps.length, ci = Math.min(sc.caps.length - 1, Math.floor(local / per));
        text = sc.caps[ci];
      }
      setCaption(text);
      bar.style.width = (t / total * 100) + '%';
      time.textContent = fmt(t) + ' / ' + fmt(total);
    }
    function loop(now) {
      if (!playing) return;
      if (last !== null) t += now - last; last = now;
      if (t >= total) { t = total - 1; render(); end(); return; }
      render(); raf = requestAnimationFrame(loop);
    }
    function play() {
      if (t >= total - 5) { t = 0; curScene = -1; }
      playing = true; last = null; film.classList.remove('is-paused', 'is-ended');
      playBtn.innerHTML = icons.pause; playBtn.setAttribute('aria-label', 'Pause brand film');
      cancelAnimationFrame(raf); raf = requestAnimationFrame(loop);
    }
    function pause() {
      playing = false; film.classList.add('is-paused');
      playBtn.innerHTML = icons.play; playBtn.setAttribute('aria-label', 'Play brand film');
    }
    function end() { pause(); film.classList.add('is-ended'); }
    playBtn.addEventListener('click', function () { playing ? pause() : play(); });
    big.addEventListener('click', play);
    film.querySelector('.film__bar').addEventListener('click', function (e) {
      var r = this.getBoundingClientRect(); t = Math.max(0, Math.min(total - 10, (e.clientX - r.left) / r.width * total));
      curScene = -1; render(); if (!playing) pause();
    });
    var userPaused = false;
    playBtn.addEventListener('click', function () { userPaused = !playing; });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (en) {
        en.forEach(function (e) {
          if (!e.isIntersecting && playing) pause();
          else if (e.isIntersecting && !playing && !userPaused && !film.classList.contains('is-ended') && body.classList.contains('ready')) play();
        });
      }, { threshold: 0.35 }).observe(film);
    }
    render();
    if (reduced) { pause(); }
    else doc.addEventListener('mka:ready', function () { setTimeout(play, 900); });
    if (body.classList.contains('ready') && !reduced) setTimeout(play, 900);
  }

  /* ---------------- About: active section in side nav ---------------- */
  var storyLinks = doc.querySelectorAll('.story__nav a');
  if (storyLinks.length && 'IntersectionObserver' in window) {
    var so = new IntersectionObserver(function (en) {
      en.forEach(function (e) {
        if (e.isIntersecting) storyLinks.forEach(function (a) { a.classList.toggle('active', a.getAttribute('href') === '#' + e.target.id); });
      });
    }, { rootMargin: '-40% 0px -55% 0px' });
    doc.querySelectorAll('.story__block').forEach(function (b) { so.observe(b); });
  }

  /* ---------------- Schedule filters ---------------- */
  var filt = doc.querySelector('[data-filters]');
  if (filt) {
    var type = '', led = '';
    var events = doc.querySelectorAll('.event'), empty = doc.querySelector('.empty');
    var apply = function () {
      var shown = 0;
      events.forEach(function (ev) {
        var ok = (!type || ev.dataset.type === type) && (!led || ev.dataset.user === led);
        ev.style.display = ok ? '' : 'none'; if (ok) shown++;
      });
      empty.style.display = shown ? 'none' : 'block';
    };
    filt.querySelectorAll('.seg button').forEach(function (b) {
      b.addEventListener('click', function () {
        filt.querySelectorAll('.seg button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
        b.setAttribute('aria-pressed', 'true'); type = b.dataset.value; apply();
      });
    });
    filt.querySelector('select').addEventListener('change', function () { led = this.value; apply(); });
  }

  /* ---------------- Contact form → email draft ---------------- */
  var form = doc.querySelector('[data-contact-form]');
  if (form) form.addEventListener('submit', function (e) {
    e.preventDefault();
    var v = function (n) { return (form.elements[n] && form.elements[n].value || '').trim(); };
    var lines = ['Name: ' + v('first') + ' ' + v('last'), 'Email: ' + v('email'), 'Phone: ' + v('phone'), 'Company: ' + v('company'), 'Industry: ' + v('industry'), '', v('message')];
    window.location.href = 'mailto:office@mka-world.com?subject=' + encodeURIComponent('Website inquiry from ' + v('first') + ' ' + v('last')) + '&body=' + encodeURIComponent(lines.join('\n'));
  });
})();
