/* Negg site script: cart, menus, product options and the home page scroll scenes. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const ROOT = document.body.dataset.root || "";
  const SHOP = document.body.dataset.shop;
  const CAT = window.CATALOG || {};
  const money = n => "$" + n.toFixed(2);
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- cart (kept in this browser; checkout hands the items to Shopify) ---------- */
  const KEY = "negg-cart";
  const load = () => { try { return (JSON.parse(localStorage.getItem(KEY)) || []).filter(l => CAT[l.id]); } catch { return []; } };
  let cart = load();
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(cart)); } catch {} render(); };
  const add = (id, q = 1) => {
    id = String(id); if (!CAT[id]) return;
    const l = cart.find(x => x.id === id);
    l ? l.q += q : cart.push({ id, q });
    save();
    const b = $(".cart-btn"); b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump");
    openDrawer();
  };
  const setQ = (id, q) => { cart = cart.map(l => l.id === id ? { ...l, q } : l).filter(l => l.q > 0); save(); };
  const checkoutUrl = () => cart.length ? `${SHOP}/cart/${cart.map(l => `${l.id}:${l.q}`).join(",")}` : `${SHOP}/cart`;
  const lineHTML = l => {
    const c = CAT[l.id];
    return `<div class="line"><a href="${ROOT}${encodeURI(c.u)}"><img src="${ROOT}${c.i}" alt=""></a>
<div><a href="${ROOT}${encodeURI(c.u)}">${c.t}</a>${c.v ? `<small>${c.v}</small>` : ""}
<div class="qty"><button type="button" data-lq="-1" data-id="${l.id}" aria-label="Fewer">−</button><input value="${l.q}" aria-label="Quantity" data-lin="${l.id}" inputmode="numeric"><button type="button" data-lq="1" data-id="${l.id}" aria-label="More">+</button></div></div>
<div class="line-end"><strong>${money(c.p * l.q)}</strong><button class="rm" type="button" data-rm="${l.id}">Remove</button></div></div>`;
  };
  function render() {
    const n = cart.reduce((s, l) => s + l.q, 0);
    const sub = cart.reduce((s, l) => s + CAT[l.id].p * l.q, 0);
    const cnt = $(".cart-btn .count"); cnt.textContent = n; cnt.hidden = !n;
    $(".cart-btn").setAttribute("aria-label", `Cart, ${n} item${n === 1 ? "" : "s"}`);
    const empty = `<div class="drawer-empty"><img src="${ROOT}assets/hero/negg-yellow.webp" alt=""><p>Your cart is empty.</p><a class="btn pri" href="${ROOT}collections/all-products.html">Shop the Negg®</a></div>`;
    $(".drawer-items").innerHTML = cart.length ? cart.map(lineHTML).join("") : empty;
    $(".drawer-ship").innerHTML = cart.length ? "Your order ships <b>free</b> within the US." : "Free domestic shipping on every order.";
    $$(".subtotal strong, [data-subtotal]").forEach(el => el.textContent = money(sub));
    $$(".checkout").forEach(a => { a.href = checkoutUrl(); a.toggleAttribute("aria-disabled", !cart.length); });
    $(".drawer-foot").hidden = !cart.length;
    const page = $("[data-cart-page]");
    if (page) page.innerHTML = cart.length ? cart.map(lineHTML).join("") : `<div class="empty"><p>Your cart is empty.</p><a class="btn pri" href="${ROOT}collections/all-products.html">Start shopping</a></div>`;
  }
  const drawer = $(".drawer"), scrim = $(".scrim");
  function openDrawer() { scrim.hidden = false; requestAnimationFrame(() => { scrim.classList.add("on"); drawer.classList.add("on"); }); drawer.setAttribute("aria-hidden", "false"); document.body.classList.add("lock"); setTimeout(() => $(".drawer-close").focus(), 50); }
  function closeDrawer() { scrim.classList.remove("on"); drawer.classList.remove("on"); drawer.setAttribute("aria-hidden", "true"); document.body.classList.remove("lock"); setTimeout(() => scrim.hidden = true, 300); }
  $(".cart-btn").addEventListener("click", openDrawer);
  $(".drawer-close").addEventListener("click", closeDrawer);
  scrim.addEventListener("click", () => { closeDrawer(); closeMenu(); });
  addEventListener("keydown", e => { if (e.key === "Escape") { closeDrawer(); closeMenu(); } });
  addEventListener("storage", e => { if (e.key === KEY) { cart = load(); render(); } });
  document.addEventListener("click", e => {
    const t = e.target.closest("[data-add],[data-lq],[data-rm]");
    if (!t) return;
    if (t.dataset.add) { e.preventDefault(); add(t.dataset.add); }
    else if (t.dataset.lq) { const l = cart.find(x => x.id === t.dataset.id); setQ(t.dataset.id, l.q + +t.dataset.lq); }
    else if (t.dataset.rm) setQ(t.dataset.rm, 0);
  });
  document.addEventListener("change", e => { if (e.target.dataset.lin) setQ(e.target.dataset.lin, Math.max(0, parseInt(e.target.value) || 0)); });
  render();

  /* ---------- header, menu ---------- */
  const nav = $(".nav"), menuBtn = $(".menu-btn");
  function closeMenu() { nav.classList.remove("on"); menuBtn.setAttribute("aria-expanded", "false"); $(".head").classList.remove("menu-open"); document.body.classList.remove("lock"); }
  menuBtn.addEventListener("click", () => {
    const on = !nav.classList.contains("on");
    if (!on) return closeMenu();
    nav.classList.add("on"); menuBtn.setAttribute("aria-expanded", "true"); $(".head").classList.add("menu-open"); document.body.classList.add("lock");
  });
  $$(".drop-btn").forEach(b => b.addEventListener("click", () => { const d = b.parentElement; d.classList.toggle("open"); b.setAttribute("aria-expanded", d.classList.contains("open")); }));

  /* ---------- reveal on scroll ---------- */
  const io = new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } }), { threshold: .05, rootMargin: "0px 0px -5% 0px" });
  $$(".rv").forEach(el => io.observe(el));

  /* ---------- home: the shake scene ----------
     Plays by itself when the page opens: the intro holds for a moment, then the film (frames from the Higgsfield
     clip, made by src/make_frames.py) runs at the clip's own speed while the captions follow it: shake, shell
     lets go, hello Negg. It ends on the peeled egg with a Replay button. */
  const scene = $("[data-scene=shake]");
  if (scene) {
    const film = $(".film", scene), cv = $("canvas", film), ctx = cv.getContext("2d"), poster = $("img", film);
    const steps = $$(".sc", scene), replay = $(".replay", scene);
    const n = +film.dataset.frames, base = film.dataset.src, imgs = new Array(n);
    const HOLD = 1400;              // ms on the intro before the film starts
    const FILM = n / 15 * 1000;     // the frames are 15 per second, so this is the clip's real length
    const CAPS = [.49, .73];        // film progress where the captions change: shell lets go, done
    // `el` is time watched: it only grows while the page is on screen, so a page opened in the background
    // (from a text message, a new tab) starts at the beginning when it is first seen
    let step = 0, last = -1, got = 0, el = 0, prev = 0, raf = 0, playing = false;
    function setStep(k) { if (k !== step) { step = k; steps.forEach((c, i) => c.classList.toggle("on", i === k)); } }
    function show(f) {
      if (f === last || !imgs[f]) return;
      ctx.drawImage(imgs[f], 0, 0, cv.width, cv.height); last = f;
      poster.style.opacity = 0;
    }
    function tick(now) {
      el += Math.min(now - prev, 100); prev = now;     // a long gap (tab hidden, phone locked) counts as one short step
      if (el < HOLD) { raf = requestAnimationFrame(tick); return; }
      const p = clamp((el - HOLD) / FILM);
      setStep(1 + CAPS.filter(c => p >= c).length);
      show(Math.round(p * (n - 1)));
      if (p < 1) raf = requestAnimationFrame(tick);
      else { playing = false; scene.classList.add("ended"); }
    }
    function play() {
      cancelAnimationFrame(raf); playing = true; scene.classList.remove("ended");
      setStep(0); last = -1; show(0); el = 0; prev = performance.now(); raf = requestAnimationFrame(tick);
    }
    // start once every frame has loaded (so it never stutters on a slow connection) and the page is on screen.
    // It plays with reduced motion too: it is a short clip that stays in place, not motion that moves the page.
    let loaded = false;
    function ready() { loaded = true; if (!document.hidden) play(); }
    for (let i = 0; i < n; i++) {
      const im = new Image(); im.decoding = "async"; im.src = `${base}${String(i + 1).padStart(3, "0")}.jpg`;
      im.onload = im.onerror = () => { if (im.naturalWidth) imgs[i] = im; if (++got === n) ready(); };
    }
    replay.addEventListener("click", play);
    // fill exactly the first screen below the shipping banner and menu
    const fit = () => scene.style.setProperty("--above", Math.round(scene.getBoundingClientRect().top + scrollY) + "px");
    fit(); addEventListener("resize", fit);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) return;
      if (loaded && !playing && last < 0) play();          // loaded while hidden: start now
      else if (playing) prev = performance.now();         // resume where it was
    });
  }

  /* ---------- home: color hover ----------
     Each color has a frame sheet from its Higgsfield clip (cap swings open, peeled egg rises). Hovering, tapping
     or focusing plays it forward with an easy ease; leaving plays it back. Sheets load as the row nears the screen. */
  const hovers = $$(".cl[data-hover]");
  if (hovers.length) {
    const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;   // ease-in-out
    const OPEN = 1500, CLOSE = 1000;   // ms for a full open / close
    const items = hovers.map(fig => {
      const cv = $("canvas", fig), it = { fig, cv, ctx: cv.getContext("2d"), n: +fig.dataset.n, cols: +fig.dataset.cols,
        sheet: null, p: 0, from: 0, to: 0, start: 0, dur: 0, raf: 0, last: -1 };
      return it;
    });
    function load(it) {
      if (it.sheet) return;
      it.sheet = new Image(); it.sheet.decoding = "async"; it.sheet.src = it.fig.dataset.hover;
      // hovered before the frames arrived: play the move now that they are here
      it.sheet.onload = () => { it.last = -1; if (it.waiting) { it.waiting = false; go(it, it.to === 1); } else draw(it); };
    }
    function draw(it) {
      if (!it.sheet || !it.sheet.complete || !it.sheet.naturalWidth) return;
      const f = Math.round(it.p * (it.n - 1));
      if (f === it.last) return;
      const w = it.cv.width, h = it.cv.height;
      it.ctx.drawImage(it.sheet, (f % it.cols) * w, Math.floor(f / it.cols) * h, w, h, 0, 0, w, h);
      it.last = f;
    }
    function go(it, open) {
      load(it);
      it.fig.classList.toggle("open", open);
      if (!it.sheet.complete || !it.sheet.naturalWidth) { it.to = open ? 1 : 0; it.waiting = true; return; }
      it.from = it.p; it.to = open ? 1 : 0; it.start = performance.now();
      // a partly open Negg takes only its share of the time to finish
      it.dur = (open ? OPEN : CLOSE) * Math.abs(it.to - it.from);
      if (reduce) it.dur = 0;
      cancelAnimationFrame(it.raf);
      const step = now => {
        const t = it.dur ? clamp((now - it.start) / it.dur) : 1;
        it.p = it.from + (it.to - it.from) * ease(t);
        draw(it);
        if (t < 1) it.raf = requestAnimationFrame(step);
      };
      it.raf = requestAnimationFrame(step);
    }
    const touch = matchMedia("(hover: none)").matches;
    items.forEach(it => {
      if (!touch) {
        it.fig.addEventListener("pointerenter", () => go(it, true));
        it.fig.addEventListener("pointerleave", () => go(it, false));
      } else {
        it.fig.addEventListener("click", () => { const open = it.to !== 1; items.forEach(o => o !== it && o.to === 1 && go(o, false)); go(it, open); });
      }
      it.fig.addEventListener("focus", () => { if (!touch) go(it, true); });
      it.fig.addEventListener("blur", () => go(it, false));
      it.fig.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(it, it.to !== 1); } });
    });
    const row = hovers[0].parentElement;
    if ("IntersectionObserver" in window) new IntersectionObserver((es, o) => es.forEach(e => { if (e.isIntersecting) { items.forEach(load); o.disconnect(); } }), { rootMargin: "300px 0px" }).observe(row);
    else items.forEach(load);
  }

  /* ---------- product page ---------- */
  const buy = $(".buy[data-product]");
  if (buy) {
    const vs = JSON.parse(buy.dataset.product);
    const nOpt = vs[0].o.length;
    let sel = [...vs.find(v => v.a)?.o || vs[0].o];
    const main = $("[data-main]");
    const qty = $("[data-qty]", buy);
    const cur = () => vs.find(v => v.o.every((x, i) => x === sel[i])) || vs[0];
    const setImg = src => { if (!src || main.getAttribute("src") === src) return; main.style.opacity = 0; setTimeout(() => { main.src = src; main.style.opacity = 1; }, 150); $$(".th").forEach(t => t.classList.toggle("on", t.dataset.img === src)); };
    function update(fromClick) {
      const v = cur();
      $("[data-price]", buy).textContent = money(+v.p);
      $("[data-compare]", buy).textContent = v.c && +v.c > +v.p ? money(+v.c) : "";
      $$("[data-opt]", buy).forEach(b => {
        const i = +b.dataset.opt, on = sel[i] === b.dataset.val;
        b.setAttribute("aria-pressed", on); b.classList.toggle("on", on);
        const test = sel.slice(); test[i] = b.dataset.val;
        const m = vs.find(x => x.o.every((y, j) => y === test[j]));
        b.classList.toggle("na", !m || !m.a);
      });
      for (let i = 0; i < nOpt; i++) { const el = $(`[data-opt-name="${i}"]`, buy); if (el) el.textContent = sel[i]; }
      const btn = $("[data-buy]", buy);
      btn.disabled = !v.a; btn.textContent = v.a ? "Add to cart" : "Sold out";
      $("[data-buynow]", buy).hidden = !v.a;
      if (fromClick && v.img) setImg(v.img);
    }
    buy.addEventListener("click", e => {
      const o = e.target.closest("[data-opt]");
      if (o) { sel[+o.dataset.opt] = o.dataset.val; update(true); }
      const q = e.target.closest("[data-q]");
      if (q) qty.value = Math.max(1, (parseInt(qty.value) || 1) + +q.dataset.q);
      if (e.target.closest("[data-buy]")) add(cur().id, Math.max(1, parseInt(qty.value) || 1));
      if (e.target.closest("[data-buynow]")) { e.preventDefault(); location.href = `${SHOP}/cart/${cur().id}:${Math.max(1, parseInt(qty.value) || 1)}`; }
    });
    $$(".th").forEach(t => t.addEventListener("click", () => setImg(t.dataset.img)));
    update(false);
  }

  /* ---------- shop sorting ---------- */
  const sortSel = $("[data-sort]");
  if (sortSel) {
    const g = $(".grid.sortable"); const orig = [...g.children];
    const price = c => parseFloat(c.querySelector(".price").textContent.replace(/[^0-9.]/g, "")) || 0;
    const name = c => c.querySelector("h3").textContent;
    sortSel.addEventListener("change", () => {
      const k = sortSel.value; const a = orig.slice();
      if (k === "lo") a.sort((x, y) => price(x) - price(y));
      if (k === "hi") a.sort((x, y) => price(y) - price(x));
      if (k === "az") a.sort((x, y) => name(x).localeCompare(name(y)));
      a.forEach(c => g.appendChild(c));
    });
  }

  /* ---------- videos: load YouTube only when played ---------- */
  $$(".video[data-yt] button").forEach(b => b.addEventListener("click", () => {
    const v = b.parentElement;
    v.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${v.dataset.yt}?autoplay=1&rel=0" title="Video" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>`;
  }));

  /* ---------- forms: Netlify Forms when hosted there, otherwise open the visitor's email app ---------- */
  $$("form[data-mailto]").forEach(f => f.addEventListener("submit", async e => {
    e.preventDefault();
    const show = k => { $$(".sent", f).forEach(s => s.hidden = !s.classList.contains(k)); };
    const mail = () => {
      const lines = $$("[data-label]", f).filter(x => x.value).map(x => `${x.dataset.label}: ${x.value}`);
      location.href = `mailto:${f.dataset.mailto}?subject=${encodeURIComponent(f.dataset.subject)}&body=${encodeURIComponent(lines.join("\n"))}`;
      show("mail");
    };
    if (location.protocol === "file:") return mail();
    try {
      const r = await fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams(new FormData(f)).toString() });
      if (!r.ok) throw 0;
      f.reset(); show("ok");
    } catch { mail(); }
  }));
})();
