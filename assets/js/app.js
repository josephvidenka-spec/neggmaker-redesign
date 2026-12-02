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

  /* ---------- home: scroll scenes ---------- */
  const progress = el => { const r = el.getBoundingClientRect(); const span = el.offsetHeight - innerHeight; return clamp(-r.top / Math.max(1, span)); };
  const intro = $("[data-scene=intro]"), peel = $("[data-scene=peel]");
  const lineImgs = intro ? $$(".lineup img", intro) : [];
  function drawIntro() {
    const p = progress(intro);
    const a = ease(clamp((p - .04) / .56));
    const stage = $(".lineup", intro);
    const w = stage.clientWidth, h = stage.clientHeight;
    const imgW = (lineImgs[3].naturalWidth / lineImgs[3].naturalHeight || .84) * h * .78;
    const ov = w < 700 ? .42 : .98;                                 // phones overlap the peelers so they stay big
    const target = Math.min(.55, (w * .96) / (imgW * (1 + 6 * ov))); // scale where all seven fit side by side
    const gap = imgW * target * ov;
    const lift = -a * h * (w < 700 ? .2 : .17);
    lineImgs.forEach(img => {
      const i = +img.dataset.i;
      const hero = i === 0;
      const s = hero ? 1 - (1 - target) * a : target * (.75 + .25 * a);
      const x = i * gap * a;
      img.style.transform = `translateX(-50%) translate(${x}px, ${lift}px) scale(${s})`;
      img.style.opacity = hero ? 1 : clamp(a * 2.2);
      img.style.zIndex = 7 - Math.abs(i);
    });
    $(".intro-copy", intro).style.transform = `translateY(${-a * 30}px)`;
    $(".intro-caption", intro).style.opacity = clamp((p - .55) / .15);
    $(".scroll-hint", intro).style.opacity = 1 - clamp(p * 12);
  }
  const P = peel && {
    negg: $(".peel-negg", peel), texts: $$(".pt", peel), dots: $$(".peel-progress i", peel), glow: $(".glow", peel),
    drops: $$(".drop", peel), shells: $$(".shell", peel), naked: $(".naked", peel), step: -1
  };
  function drawPeel() {
    const p = progress(peel);
    const step = p < .24 ? 0 : p < .48 ? 1 : p < .76 ? 2 : 3;
    if (step !== P.step) { P.step = step; P.texts.forEach((t, i) => t.classList.toggle("on", i === step)); P.dots.forEach((d, i) => d.classList.toggle("on", i === step)); }
    // 1: water drops fall into the Negg
    const q1 = clamp(p / .24);
    P.drops.forEach((d, i) => {
      const t = (q1 * 2.4 + i / 3) % 1;
      const on = p < .26;
      d.setAttribute("transform", `translate(${200 + (i - 1) * 22} ${70 + t * 120})`);
      d.style.opacity = on ? Math.sin(t * Math.PI) : 0;
    });
    // 2: cap snaps down; 3: shake; 4: Negg slides away and the naked egg rises
    const q2 = clamp((p - .24) / .24), q3 = clamp((p - .48) / .28), q4 = clamp((p - .76) / .2);
    const snap = step === 1 ? Math.sin(q2 * Math.PI * 3) * (1 - q2) : 0;
    const env = Math.sin(q3 * Math.PI);
    const ang = reduce ? 0 : Math.sin(q3 * Math.PI * 16) * 16 * env;
    const dx = reduce ? 0 : Math.sin(q3 * Math.PI * 16 + 1) * 16 * env;
    const out = ease(q4);
    const away = P.negg.parentElement.clientWidth * (innerWidth < 900 ? .75 : .45);
    P.negg.style.transform = `translate(${dx - out * away}px, ${snap * 10}px) rotate(${ang - out * 10}deg) scale(${1 - snap * .03 - out * .15}, ${1 - snap * .06 - out * .15})`;
    P.negg.style.opacity = 1 - out;
    // shell pieces fly out while shaking and drift during the reveal
    const f = clamp((q3 - .25) / .75) + q4 * .4;
    P.shells.forEach((s, i) => {
      const r = 70 + f * 110 + (i % 3) * 10;
      s.setAttribute("transform", `translate(${200 + +s.dataset.sx * r} ${205 + +s.dataset.sy * r}) rotate(${f * 220 * (i % 2 ? 1 : -1)})`);
      s.style.opacity = q3 > .25 ? clamp(1.4 - q4 * 1.4) : 0;
    });
    const k = ease(q4);
    P.naked.setAttribute("transform", `translate(${200 + k * (innerWidth < 900 ? 0 : 30)} ${215 - k * 15}) scale(${.35 + .65 * k})`);
    P.naked.style.opacity = k;
    P.glow.style.opacity = .3 + k * .7;
  }
  const head = $(".head");
  function headTone() { if (!peel) return; const r = peel.getBoundingClientRect(); head.classList.toggle("dark", r.top < 56 && r.bottom > 56); }
  let ticking = false;
  function frame() { ticking = false; if (intro) drawIntro(); if (peel) { drawPeel(); headTone(); } }
  if (intro || peel) {
    const req = () => { if (!ticking) { ticking = true; requestAnimationFrame(frame); } };
    addEventListener("scroll", req, { passive: true }); addEventListener("resize", req);
    lineImgs.forEach(i => i.complete || i.addEventListener("load", req));
    frame();
  }
  $$("[data-rail]").forEach(b => b.addEventListener("click", () => { const r = b.closest(".wrap").querySelector(".rail"); r.scrollBy({ left: +b.dataset.rail * r.clientWidth * .8, behavior: "smooth" }); }));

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
