"""Builds every page of the Negg site from src/data.json (made by gather.py).

    python3 src/build.py

Pages keep Shopify's addresses (/products/..., /collections/..., /blogs/..., /pages/...)
so existing links and search results keep working once the site is hosted.
"""
import hashlib
import glob, html, json, os, re, shutil
from datetime import date
from urllib.parse import quote

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
D = json.load(open(os.path.join(SRC, "data.json")))

# ---- settings -------------------------------------------------------------------------------
SITE = "https://neggmaker.com"
SHOP = "https://neggmaker.com"          # Shopify store that handles checkout (cart links go to SHOP/cart/...)
STORE_LOCATOR = "https://neggmaker.com/apps/store-locator"
PHONE, TEL = "(203) 594-7781", "tel:+12035947781"
EMAIL = "help@peelanegg.com"
WHOLESALE_EMAIL = "smtorgan@peelanegg.com"
ADDRESS = ["Airigan Solutions, LLC", "107 John Street, Suite 1-C", "Southport, CT 06890"]
SOCIAL = [("Facebook", "https://www.facebook.com/neggmaker"), ("Instagram", "https://www.instagram.com/neggmaker"),
          ("YouTube", "https://www.youtube.com/channel/UCJnjlcO4rJtMDBNKps2-HZQ"),
          ("Pinterest", "https://www.pinterest.com/neggmaker"), ("X", "https://x.com/neggmaker")]
FAIRE = "https://www.faire.com/brand/bw_vk256ufp5k"
# The bar across the top of every page. Change or empty the second line after the holidays.
ANNOUNCE = ["Free domestic shipping, every day, on everything", "Order by December 16 for Christmas delivery"]
YEAR = date.today().year

BLOG_NAMES = {"easy-fast-fun": ("Bonnie's Kitchen", "Recipes from Bonnie's kitchen: deviled eggs, salads and everything a perfectly peeled egg makes better."),
              "news": ("Who Knew?", "Egg facts, kitchen science and news from the Negg® team."),
              "how-to": ("How-To", "Tips for peeling, boiling and getting the most out of your Negg®."),
              "seasonal-events": ("Seasonal", "Egg ideas for every holiday on the calendar."),
              "archive": ("Archive", "Older recipes and stories from the Negg® kitchen.")}
BLOG_ORDER = ["easy-fast-fun", "news", "how-to", "seasonal-events", "archive"]
COLL_ORDER = ["all-products", "egg-peelers", "negg-deviled-egg-seasoning-mixes", "deviled-egg-kit",
              "deviled-egg-serving-trays", "kitchen-towels", "kitchen-accessories"]
COLL_BLURB = {"all-products": "Everything from the Negg® kitchen.",
              "egg-peelers": "The Negg® peels a hard-boiled egg in a few shakes. Made in the USA, in seven colors.",
              "negg-deviled-egg-seasoning-mixes": "Award-winning deviled egg seasoning in four flavors: Classic, Cajun, Curry and Smoky Ham.",
              "deviled-egg-kit": "Everything for a platter of deviled eggs, boxed and ready to give.",
              "deviled-egg-serving-trays": "Platters and trays made for deviled eggs.",
              "kitchen-towels": "Flour sack and cotton dish towels, including our own “Get the Shell Outta Here.”",
              "kitchen-accessories": "Platters, towels, salt and pepper sets and other kitchen favorites."}
SWATCH = {"red": "#d8262c", "yellow": "#f6cd1c", "fuchsia": "#d4277c", "fuchsia pink": "#d4277c", "green": "#1c8b3d",
          "white": "#ffffff", "black": "#1e1e1e", "blue": "#1f4fb5"}

from urllib.parse import unquote
for _a in D["articles"]: _a["handle"] = unquote(_a["handle"])
P = {p["handle"]: p for p in D["products"]}
C = {c["handle"]: c for c in D["collections"]}
A = D["articles"]
e = html.escape

# ---- helpers --------------------------------------------------------------------------------
def href(path, root):
    """site path like 'products/x.html' -> relative link from the current page"""
    return root + quote(path, safe="/#?=&.:")

def route(url):
    """Shopify URL -> our file path, or None if it is not a page on this site"""
    u = re.sub(r"^https?://(www\.)?(neggmaker\.com|theneggeggproducts\.myshopify\.com)", "", url).split("?")[0]
    if not u.startswith("/"): return None
    frag = ""
    if "#" in u: u, frag = u.split("#", 1); frag = "#" + frag
    u = u.rstrip("/")
    m = re.match(r"^(?:/collections/[^/]+)?/products/([^/]+)$", u)
    if m:
        h = m.group(1)
        h = h if h in P else re.sub(r"-\d+$", "", h)
        return (f"products/{h}.html" if h in P else "collections/all-products.html") + frag
    m = re.match(r"^/collections/([^/]+)$", u)
    if m: return f"collections/{m.group(1) if m.group(1) in C else 'all-products'}.html" + frag
    m = re.match(r"^/blogs/([^/]+)(?:/tagged/.*)?$", u)
    if m: return f"blogs/{m.group(1) if m.group(1) in BLOG_NAMES else 'easy-fast-fun'}.html" + frag
    m = re.match(r"^/blogs/([^/]+)/([^/]+)$", u)
    if m:
        b, h = m.groups()
        hit = next((a for a in A if a["handle"] == h and a["blog"] == b), None) or next((a for a in A if a["handle"] == h), None) \
            or next((a for a in A if a["handle"] in h or h in a["handle"]), None)
        if not hit and "boil" in h: return "pages/perfect-hard-boiled-eggs.html" + frag
        return (f"blogs/{hit['blog']}/{hit['handle']}.html" if hit else f"blogs/{b if b in BLOG_NAMES else 'easy-fast-fun'}.html") + frag
    m = re.match(r"^/pages/([^/]+)$", u)
    if m:
        h = {"contact": "contact-us"}.get(m.group(1), m.group(1))
        if h not in D["pages"]: h = "perfect-hard-boiled-eggs" if "boil" in h else "faqs"
        return f"pages/{h}.html" + frag
    if u in ("", "/"): return "index.html" + frag
    if u == "/cart": return "cart.html"
    return None

def relink(h, root):
    def fix(m):
        url = html.unescape(m.group(1))
        pv = re.search(r"/admin/.*previewPath=([^&]+)", url)
        if pv: url = unquote(pv.group(1))
        elif "/admin/" in url: return 'href="#"' 
        r = route(unquote(url))
        if r: return f'href="{href(r, root)}"'
        if url.startswith("/"): return f'href="{SITE}{e(url)}" target="_blank" rel="noopener"'
        if url.startswith("http"): return f'href="{e(url)}" target="_blank" rel="noopener"'
        if "How%20To%20Use%20The%20Negg" in url or "How To Use The Negg" in url: return f'href="{href("blogs/how-to/how-to-use-the-negg.html", root)}"'
        return m.group(0)
    h = re.sub(r'href="([^"]*)"', fix, h)
    return h.replace("{{ROOT}}", root)

def money(x): return f"${float(x):,.2f}"
def fdate(s):
    if not s: return ""
    y, m, d = map(int, s.split("-"))
    return f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m-1]} {d}, {y}"
def plain(h): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()
def excerpt(h, n=150):
    t = plain(h)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"

def price_range(p):
    ps = sorted({float(v["price"]) for v in p["variants"]})
    return money(ps[0]) if len(ps) == 1 else f"From {money(ps[0])}"
def compare(p):
    v = p["variants"][0]
    return money(v["compare"]) if v.get("compare") and float(v["compare"]) > float(v["price"]) else ""
def available(p): return any(v["available"] for v in p["variants"])
def short_title(t): return re.sub(r"\s+", " ", t.replace("“", "").replace("”", "")).strip()

def thumb(path, root, alt="", cls="", sizes=""):
    return f'<img src="{href(path, root)}" alt="{e(alt)}" loading="lazy" decoding="async"{f" class={cls}" if cls else ""}>'

def card(p, root):
    cmp = compare(p)
    badge = '<span class="badge out">Sold out</span>' if not available(p) else ('<span class="badge">Sale</span>' if cmp else "")
    swatches = ""
    colors = list(dict.fromkeys(v["title"].split(" / ")[-1].lower() for v in p["variants"]))
    if all(c in SWATCH for c in colors) and len(colors) > 1:
        swatches = '<span class="dots">' + "".join(f'<i style="--c:{SWATCH[c]}" title="{e(c.title())}"></i>' for c in colors) + "</span>"
    v0 = p["variants"][0]
    quick = (f'<button class="quick" data-add="{v0["id"]}" aria-label="Add {e(short_title(p["title"]))} to cart">Add<span> to cart</span></button>'
             if len(p["variants"]) == 1 and v0["available"] else "")
    img = thumb(p["images"][0], root, p["title"]) if p["images"] else ""
    return f'''<article class="card"><a class="card-link" href="{href(f'products/{p["handle"]}.html', root)}">
<div class="card-img">{img}{badge}</div>
<h3>{e(short_title(p["title"]))}</h3></a>
<div class="card-foot"><span class="price">{price_range(p)}{f' <s>{cmp}</s>' if cmp else ''}</span>{swatches}{quick}</div></article>'''

def grid(handles, root, cls=""):
    return f'<div class="grid {cls}">' + "".join(card(P[h], root) for h in handles if h in P) + "</div>"

def acard(a, root, big=False):
    img = thumb(a["image"], root, a["title"]) if a["image"] else '<div class="noimg"></div>'
    blog = BLOG_NAMES.get(a["blog"], (a["blog"], ""))[0]
    return f'''<a class="acard{' big' if big else ''}" href="{href(f'blogs/{a["blog"]}/{a["handle"]}.html', root)}">
<div class="acard-img">{img}</div><div class="acard-body"><span class="eyebrow">{e(blog)}{f' · {fdate(a["date"])}' if a["date"] else ''}</span>
<h3>{e(a["title"])}</h3>{f'<p>{e(excerpt(a["body"], 120))}</p>' if big else ''}</div></a>'''

def yt(vid, title="Video"):
    return (f'<div class="video" data-yt="{vid}"><button type="button" aria-label="Play video: {e(title)}">'
            f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy"><span class="play"></span></button></div>')

ICON = {
 "cart": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h2l2.4 11.2a1 1 0 0 0 1 .8h9.2a1 1 0 0 0 1-.8L20.5 8H6.2"/><circle cx="9.5" cy="20" r="1.4"/><circle cx="17" cy="20" r="1.4"/></svg>',
 "menu": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
 "close": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>',
 "truck": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h11v9H3zM14 9h4l3 3v3h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/></svg>',
 "heart": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>',
 "clock": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
 "flag": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 21V4M5 4h12l-2 4 2 4H5"/></svg>',
 "arrow": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
 "chev": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
 "phone": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A16 16 0 0 1 4 5a1 1 0 0 1 1-1"/></svg>',
 "mail": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
 "pin": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7-6.3-7-12a7 7 0 0 1 14 0c0 5.7-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/></svg>',
}

# ---- page frame -----------------------------------------------------------------------------
def nav(root, active):
    shop = "".join(f'<a href="{href(f"collections/{h}.html", root)}">{e(C[h]["title"])}</a>' for h in COLL_ORDER)
    blogs = "".join(f'<a href="{href(f"blogs/{b}.html", root)}">{e(BLOG_NAMES[b][0])}</a>' for b in BLOG_ORDER)
    def cur(k): return ' aria-current="page"' if active == k else ""
    return f'''<nav class="nav" aria-label="Main">
<div class="drop"><a href="{href('collections/all-products.html', root)}"{cur('shop')}>Shop</a><button type="button" class="drop-btn" aria-label="Shop categories" aria-expanded="false">{ICON['chev']}</button><div class="drop-menu">{shop}</div></div>
<a href="{href('blogs/how-to/how-to-use-the-negg.html', root)}"{cur('how')}>How it works</a>
<a href="{href('blogs/easy-fast-fun.html', root)}"{cur('recipes')}>Recipes</a>
<div class="drop"><a href="{href('blogs/news.html', root)}"{cur('blog')}>Blog</a><button type="button" class="drop-btn" aria-label="Blog sections" aria-expanded="false">{ICON['chev']}</button><div class="drop-menu">{blogs}</div></div>
<a href="{href('pages/wholesale-inquiries.html', root)}"{cur('wholesale')}>Wholesale</a>
<a href="{STORE_LOCATOR}" target="_blank" rel="noopener">Find a store</a>
</nav>'''

def logo(root):
    return (f'<a class="logo" href="{href("index.html", root)}" aria-label="Negg egg products, home">'
            f'<img src="{href("assets/brand/negg-egg.png", root)}" alt="" width="46" height="50">'
            f'<span><small>Easy, Fast &amp; Fun!</small>egg products</span></a>')

def frame(path, title, desc, body, active="", og_img="assets/hero/negg-red.webp", extra_head=""):
    depth = path.count("/")
    root = "../" * depth
    canon = SITE + "/" + ("" if path == "index.html" else path[:-5])
    foot_shop = "".join(f'<li><a href="{href(f"collections/{h}.html", root)}">{e(C[h]["title"])}</a></li>' for h in COLL_ORDER)
    social = "".join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in SOCIAL)
    ann = "".join(f"<span>{e(a)}</span>" for a in ANNOUNCE if a)
    doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}/{og_img}"><meta property="og:type" content="website">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="{href('assets/brand/negg-egg.png', root)}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="{href('assets/css/styles.css', root)}?v={ver('assets/css/styles.css')}">
{extra_head}</head>
<body data-root="{root}" data-shop="{SHOP}">
<a class="skip" href="#main">Skip to content</a>
<div class="announce">{ann}</div>
<header class="head"><div class="wrap head-in">
<button class="icon-btn menu-btn" type="button" aria-label="Menu" aria-expanded="false">{ICON['menu']}{ICON['close']}</button>
{logo(root)}
{nav(root, active)}
<button class="icon-btn cart-btn" type="button" aria-label="Cart">{ICON['cart']}<span class="count" hidden>0</span></button>
</div></header>
<main id="main">
{body}
</main>
<footer class="foot">
<div class="wrap foot-top">
<div class="foot-brand">{logo(root)}<p>Peeling hard-boiled eggs is easy with the Negg®. Made in the USA by the inventors in Southport, Connecticut.</p>
<div class="social">{social}</div></div>
<div><h4>Shop</h4><ul>{foot_shop}</ul></div>
<div><h4>Help</h4><ul>
<li><a href="{href('pages/faqs.html', root)}">Frequently asked questions</a></li>
<li><a href="{href('blogs/how-to/how-to-use-the-negg.html', root)}">How to use the Negg®</a></li>
<li><a href="{href('pages/perfect-hard-boiled-eggs.html', root)}">How to hard boil an egg</a></li>
<li><a href="{href('pages/return-policy.html', root)}">Return policy</a></li>
<li><a href="{href('pages/contact-us.html', root)}">Contact us</a></li>
<li><a href="{STORE_LOCATOR}" target="_blank" rel="noopener">Find a store near you</a></li></ul></div>
<div><h4>About</h4><ul>
<li><a href="{href('blogs/news/problems-and-solutions.html', root)}">Our story</a></li>
<li><a href="{href('pages/bonnieskitchen.html', root)}">Bonnie's Kitchen</a></li>
<li><a href="{href('pages/more-reviews-of-negg.html', root)}">Press</a></li>
<li><a href="{href('pages/wholesale-inquiries.html', root)}">Wholesale ordering</a></li>
<li><a href="{href('pages/the-negg-patent.html', root)}">Patent information</a></li></ul></div>
<div><h4>Get in touch</h4><ul class="contact-list">
<li><a href="{TEL}">{ICON['phone']}{PHONE}</a></li>
<li><a href="mailto:{EMAIL}">{ICON['mail']}{EMAIL}</a></li>
<li><span>{ICON['pin']}{'<br>'.join(e(a) for a in ADDRESS[1:])}</span></li></ul></div>
</div>
<div class="wrap foot-bot"><p>© {YEAR} Airigan Solutions, LLC. Negg® is a registered trademark of Airigan Solutions, LLC.</p>
<p><a href="{href('pages/privacy-policy.html', root)}">Privacy</a><a href="{href('pages/terms-and-conditions.html', root)}">Terms</a><a href="{href('pages/return-policy.html', root)}">Returns</a></p></div>
</footer>
<div class="scrim" hidden></div>
<aside class="drawer" aria-label="Cart" aria-hidden="true">
<div class="drawer-head"><h2>Your cart</h2><button class="icon-btn drawer-close" type="button" aria-label="Close cart">{ICON['close']}</button></div>
<div class="drawer-ship"></div>
<div class="drawer-items"></div>
<div class="drawer-foot"><div class="subtotal"><span>Subtotal</span><strong>$0.00</strong></div>
<p class="fine">Shipping is free within the US. Taxes are calculated at checkout.</p>
<a class="btn pri wide checkout" href="{SHOP}/cart">Check out securely</a>
<a class="btn ghost wide" href="{href('cart.html', root)}">View cart</a></div>
</aside>
<div class="toast" role="status" aria-live="polite"></div>
<script src="{href('assets/js/catalog.js', root)}?v={ver('assets/js/catalog.js')}"></script>
<script src="{href('assets/js/app.js', root)}?v={ver('assets/js/app.js')}"></script>
</body>
</html>
'''
    out = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc = relink(doc, root)
    open(out, "w").write(doc)
    PAGES.append(path)
    return root

PAGES = []

def hero_band(eyebrow, h1, lede="", crumbs=None, root="", cls=""):
    cr = ""
    if crumbs:
        cr = '<nav class="crumbs" aria-label="Breadcrumb">' + " / ".join(
            f'<a href="{href(p, root)}">{e(t)}</a>' if p else f"<span>{e(t)}</span>" for t, p in crumbs) + "</nav>"
    return f'''<section class="band {cls}"><div class="wrap">{cr}{f'<span class="eyebrow">{e(eyebrow)}</span>' if eyebrow else ''}<h1>{h1}</h1>{f'<p class="lede">{lede}</p>' if lede else ''}</div></section>'''

PERKS = [("truck", "Free domestic shipping", "Every day, on everything."),
         ("heart", "100% guaranteed", "The only thing we hate more than peeling eggs by hand is unhappy customers."),
         ("clock", "Same-day shipping", "Order before 2:00pm EST, Monday through Friday, and it ships today."),
         ("flag", "Made in the USA", "Protected by US Patent #9,968,211.")]
def perks(cls=""):
    return f'<div class="perks {cls}">' + "".join(f'<div class="perk">{ICON[i]}<div><strong>{e(t)}</strong><span>{e(d)}</span></div></div>' for i, t, d in PERKS) + "</div>"

def cta_peeler(root):
    return f'''<section class="cta-band"><div class="wrap cta-in">
<img src="{href('assets/hero/negg-yellow.webp', root)}" alt="" class="cta-img">
<div><h2>Get the shell outta here.</h2><p>Peel a hard-boiled egg in a few shakes, guaranteed. In seven colors, made in the USA.</p>
<a class="btn pri" href="{href('products/the-negg-the-worlds-greatest-boiled-egg-peeler.html', root)}">Shop the Negg® · $17.95</a></div></div></section>'''

# ---- home -----------------------------------------------------------------------------------
def build_home():
    root = ""
    peeler = P["the-negg-the-worlds-greatest-boiled-egg-peeler"]
    pid = peeler["variants"][0]["id"]
    flavors = [("deviled-egg-seasoning-mix-classic", "Classic", "classic", "The one that started it all."),
               ("negg-deviled-egg-seasonings-cajun", "Cajun", "cajun", "A little Louisiana heat."),
               ("negg®-deviled-egg-seasoning-curry", "Curry", "curry", "Warm, golden and fragrant."),
               ("negg-smoky-ham-deviled-egg-seasoning-mix", "Smoky Ham", "smoky", "Smoky, savory, picnic-ready."),
               ("negg-deviled-egg-seasoning-sample-pack", "Sample Pack", "sample", "All four flavors to try.")]
    fl = "".join(f'<a class="flavor fl-{k}" href="{href(f"products/{h}.html", root)}"><span class="fn">Deviled egg seasoning</span><strong>{n}</strong><span class="d">{d}</span>'
                 f'<img src="{href(P[h]["images"][0], root)}" alt="Negg deviled egg seasoning, {n}" loading="lazy"><span class="fp">{price_range(P[h])}<b>Buy ›</b></span></a>'
                 for h, n, k, d in flavors if h in P)
    quotes = [("This hard-boiled egg peeler really is all it's cracked up to be.", "Allrecipes"),
              ("This genius tool makes peeling hard-boiled eggs fun.", "Taste of Home"),
              ("Peel perfectly hard boiled eggs every time with the Negg.", "Yahoo! Life")]
    q_html = "".join(f'<figure class="quote rv rv-d{i}"><blockquote>“{e(q)}”</blockquote><figcaption>{e(s)}</figcaption></figure>' for i, (q, s) in enumerate(quotes))
    recipes = sorted([a for a in A if a["blog"] == "easy-fast-fun" and a["image"]], key=lambda a: a["date"] or "", reverse=True)
    best = ["the-negg-the-worlds-greatest-boiled-egg-peeler", "negg-two-pack", "the-negg-four-pack", "egg-peeler-and-seasoning-mix-sample",
            "negg-deviled-egg-master-kit", "deviled-egg-master-kit", "deviled-egg-master-kit-traveller-edition", "negg-deviled-egg-piping-kit"]
    deviled = next((a for a in recipes if "classic" in a["handle"]), recipes[0])
    nframes = len(glob.glob(os.path.join(ROOT, "assets/anim/frames/*.jpg")))
    # each color plays its own Higgsfield clip on hover: the cap swings open and a peeled egg rises
    # (frame sheets from src/make_hover.py; app.js steps through them)
    hpath = os.path.join(ROOT, "assets/anim/hover.json")
    hinfo = json.load(open(hpath)) if os.path.exists(hpath) else {}
    def color_fig(i, c):
        if c not in hinfo:   # no clip yet: the plain photo
            return (f'<figure class="cl rv rv-d{i % 4}"><div class="neg"><img class="still" src="{href(f"assets/hero/negg-{c}.webp", root)}" alt="The Negg in {c}" loading="lazy"></div>'
                    f'<figcaption>{c.title()}</figcaption></figure>')
        h = hinfo[c]
        return (f'<figure class="cl rv rv-d{i % 4}" tabindex="0" data-hover="{href(f"assets/anim/hover/{c}.webp", root)}?v={ver(f"assets/anim/hover/{c}.webp")}" data-n="{h['n']}" data-cols="{h['cols']}">'
                f'<div class="neg" style="aspect-ratio:{h['w']}/{h['h']}"><img src="{href(f"assets/anim/hover/{c}-0.webp", root)}?v={ver(f"assets/anim/hover/{c}-0.webp")}" alt="The Negg in {c}" loading="lazy">'
                f'<canvas width="{h['w']}" height="{h['h']}" aria-hidden="true"></canvas></div>'
                f'<figcaption>{c.title()}</figcaption></figure>')
    colors_row = "".join(color_fig(i, c) for i, c in enumerate(["red", "yellow", "fuchsia", "green", "white", "black", "blue"]))
    body = f'''
<section class="shake" data-scene="shake" aria-label="The Negg peeling an egg">
<div class="shake-stage">
<div class="shake-copy">
<div class="sc on"><span class="eyebrow">The Negg®</span><h1>Peel an egg in seconds.</h1><p class="lede">The world's #1 selling egg peeler.</p>
<div class="btnrow"><button class="btn pri" type="button" data-add="{pid}">Buy · $17.95</button><a class="link" href="#colors">Pick your color {ICON['arrow']}</a></div></div>
<div class="sc"><span class="eyebrow">Step one</span><h2>Give it a few shakes.</h2><p class="lede">A little water, snap on the cap, and shake. About twelve times.</p></div>
<div class="sc"><span class="eyebrow">Step two</span><h2>The shell lets go.</h2><p class="lede">Sharp at first, then a thud as the shell breaks away from the egg.</p></div>
<div class="sc"><span class="eyebrow">Done</span><h2>Hello, Negg.</h2><p class="lede">A perfectly peeled hard-boiled egg. Negg® stands for <em>naked egg</em>.</p>
<div class="btnrow"><button class="btn pri" type="button" data-add="{pid}">Buy · $17.95</button><a class="link" href="{href('blogs/how-to/how-to-use-the-negg.html', root)}">Watch the video {ICON['arrow']}</a></div></div>
</div>
<div class="film-area"><div class="film" data-frames="{nframes}" data-src="{href('assets/anim/frames/', root)}">
<img src="{href('assets/anim/frames/001.jpg', root)}" alt="The Negg egg peeler with a hard-boiled egg inside" fetchpriority="high"><canvas width="720" height="720" aria-hidden="true"></canvas>
</div></div>
<button class="replay" type="button"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M4 12a8 8 0 1 0 2.4-5.7M4 4v4.5h4.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>Replay</button>
</div>
</section>

<section class="colors" id="colors"><div class="wrap">
<div class="big-head rv"><h2>Seven colors.<br>One perfect peel.</h2><p class="lede">Made in the USA. Dishwasher safe. $17.95.</p></div>
<div class="color-row">{colors_row}</div>
<div class="btnrow center"><a class="btn pri" href="{href('products/the-negg-the-worlds-greatest-boiled-egg-peeler.html', root)}">Choose your color</a></div>
</div></section>

<section class="bento-sec"><div class="wrap">
<div class="big-head rv"><h2>Small gadget.<br>Big deal.</h2><p class="lede">Invented in Connecticut by people who were tired of picking shell off their eggs.</p></div>
<div class="bento">
<div class="tile w4 h2 dark rv"><img class="flat" src="{href('assets/studio/negg-black-dark.webp', root)}" alt="" loading="lazy"><div class="k">95%</div><p class="t">of eggs peel perfectly.<br><span>The rest roll right out with a nudge.</span></p></div>
<div class="tile w2 rv rv-d1"><div class="k">¼ cup</div><p class="t">of water. <span>That's all it takes.</span></p></div>
<div class="tile w2 yolk rv rv-d2"><div class="k" style="background:none;color:#1d1d1f">12</div><p class="t">shakes, give or take. <span>You'll hear the shell let go.</span></p></div>
<div class="tile w3 rv"><div class="k">7</div><p class="t">colors. <span>Red, yellow, fuchsia, green, white, black and blue.</span></p></div>
<div class="tile w3 rv rv-d1"><div class="k">USA</div><p class="t">Made in America. <span>Protected by US Patent #9,968,211.</span></p></div>
<a class="tile w2 photo rv" href="{href(f'blogs/easy-fast-fun/{deviled["handle"]}.html', root)}"><img class="flat" src="{href(deviled['image'], root)}" alt="" loading="lazy"><p class="t">Deviled eggs, minus the fuss. <span>Get the recipe ›</span></p></a>
<div class="tile w4 rv rv-d1"><img class="sofi-badge" src="{href('assets/brand/SOFI_jpg.webp', root)}" alt="2021 sofi Award New Product Winner" loading="lazy"><div class="k">sofi™</div><p class="t">2021 Award winner. <span>Our deviled egg seasonings won New Product of the Year from the Specialty Food Association.</span></p></div>
</div>
</div></section>

<section class="season"><div class="wrap">
<div class="sec-head row"><div><h2>Deviled eggs, done in a packet.</h2><p>Mix with mayo and the yolks of a dozen eggs. Stir. Fill.</p></div>
<div class="rail-nav"><button type="button" data-rail="-1" aria-label="Previous"><svg viewBox="0 0 24 24"><path d="m15 6-6 6 6 6"/></svg></button><button type="button" data-rail="1" aria-label="Next"><svg viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></svg></button></div></div>
<div class="rail">{fl}</div>
</div></section>

<section class="sec"><div class="wrap">
<div class="sec-head row"><div><h2>Shop the Negg®.</h2></div><a class="link" href="{href('collections/all-products.html', root)}">Shop all products {ICON['arrow']}</a></div>
{grid(best, root)}
</div></section>

<section class="quotes sec gray"><div class="wrap"><div class="big-head rv"><h2>People are talking.</h2></div><div class="quote-row">{q_html}</div>
<a class="link" href="{href('pages/more-reviews-of-negg.html', root)}">Read more press {ICON['arrow']}</a></div></section>

<section class="story"><div class="wrap story-in">
<div class="story-img"><img src="{href('assets/brand/BONNIE-ABOUTUS.webp', root)}" alt="Negg co-inventor Bonnie Tyler with boxes of Negg egg peelers" loading="lazy"></div>
<div class="story-copy rv"><span class="eyebrow">Our story</span><h2>Problems and solutions.</h2>
<p>If there is an easier way to do things in the kitchen, count us in. Little did we know when we started this adventure that peeling eggs was the nemesis of most home cooks. We thought peeling eggs was our personal frustration.</p>
<div class="btnrow"><a class="btn ghost" href="{href('blogs/news/problems-and-solutions.html', root)}">Read our story</a><a class="link" href="{href('pages/bonnieskitchen.html', root)}">Visit Bonnie's Kitchen {ICON['arrow']}</a></div></div>
</div></section>

<section class="sec"><div class="wrap">
<div class="sec-head row"><div><h2>From Bonnie's Kitchen.</h2></div><a class="link" href="{href('blogs/easy-fast-fun.html', root)}">All recipes {ICON['arrow']}</a></div>
<div class="agrid">{"".join(acard(a, root) for a in recipes[:4])}</div>
</div></section>

<section class="perks-sec"><div class="wrap">{perks()}</div></section>
'''
    frame("index.html", "The Negg® Egg Peeler & Deviled Egg Seasonings | Negg Egg Products",
          "Peeling hard boiled eggs is easy with the Negg® egg peeler. Make deviled eggs with award-winning Negg® seasoning in Classic, Cajun, Curry and Smoky Ham. Made in the USA.",
          body, "home")

# ---- collections ----------------------------------------------------------------------------
def build_collections():
    for h in COLL_ORDER:
        c = C[h]
        names = [x for x in c["products"] if x in P]
        names.sort(key=lambda x: (not available(P[x]),))
        root = "../"
        chips = "".join(f'<a class="chip{" on" if k == h else ""}" href="{href(f"collections/{k}.html", root)}">{e(C[k]["title"])} <span>{len(C[k]["products"])}</span></a>' for k in COLL_ORDER)
        body = hero_band("Shop", e(c["title"]), e(COLL_BLURB.get(h, "")), [("Home", "index.html"), ("Shop", "collections/all-products.html" if h != "all-products" else None)] + ([(c["title"], None)] if h != "all-products" else []), root, "band-shop")
        body += f'''<section class="sec shop"><div class="wrap">
<div class="chips" role="navigation" aria-label="Categories">{chips}</div>
<div class="shop-bar"><span>{len(names)} products</span>
<label class="sort">Sort <select data-sort><option value="">Featured</option><option value="lo">Price, low to high</option><option value="hi">Price, high to low</option><option value="az">Name, A to Z</option></select></label></div>
{grid(names, root, "sortable")}
</div></section>{perks_band(root)}'''
        frame(f"collections/{h}.html", f"{c['title']} | Negg Egg Products", COLL_BLURB.get(h, c["title"]), body, "shop")
    shutil.copy(os.path.join(ROOT, "collections/all-products.html"), os.path.join(ROOT, "collections/all.html"))

def perks_band(root): return f'<section class="sec perks-sec"><div class="wrap">{perks()}</div></section>'

# ---- products -------------------------------------------------------------------------------
PEELER_FAQ = [("How much water should I put in the Negg®?", "A 1/4 cup of water will do the trick. Just fill the bottom cap to the rim."),
              ("How many shakes do I need?", "It varies. 12 shakes is not unusual. The first few shakes give a sharp sound and feel, and as the shell releases it becomes more of a thud. When you see the white come through the shell, you are done."),
              ("Is there a recommended way to boil eggs for the Negg®?", "Start the eggs in boiling water. Boil for 12 minutes (large eggs), then plunge into an ice bath to stop the cooking.")]

def faq(items): return '<div class="faq">' + "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items) + "</div>"

def build_products():
    for p in D["products"]:
        root = "../"
        h = p["handle"]
        colls = [c for c in COLL_ORDER[1:] if h in C[c]["products"]]
        main = colls[0] if colls else "all-products"
        imgs = p["images"] or ["assets/brand/negg-egg.png"]
        gallery = "".join(f'<button type="button" class="th{" on" if i == 0 else ""}" data-img="{href(im, root)}" aria-label="Show image {i+1}"><img src="{href(im, root)}" alt="" loading="lazy"></button>' for i, im in enumerate(imgs))
        variants = [{"id": v["id"], "o": v["title"].split(" / ") if v["title"] != "Default Title" else [], "p": v["price"], "c": v["compare"], "a": v["available"],
                     "img": href(v["image"], root) if v["image"] else None} for v in p["variants"]]
        opts = ""
        if p["variants"][0]["title"] != "Default Title":
            for i, name in enumerate(p["options"]):
                vals = []
                for v in variants:
                    if i < len(v["o"]) and v["o"][i] not in vals: vals.append(v["o"][i])
                is_color = all(x.lower() in SWATCH for x in vals)
                btns = "".join(
                    (f'<button type="button" class="sw" style="--c:{SWATCH[x.lower()]}" data-opt="{i}" data-val="{e(x)}" aria-label="{e(x)}" aria-pressed="false"></button>' if is_color
                     else f'<button type="button" class="pill" data-opt="{i}" data-val="{e(x)}" aria-pressed="false">{e(x)}</button>') for x in vals)
                opts += f'<div class="opt"><span class="opt-label">{e(name)}: <strong data-opt-name="{i}"></strong></span><div class="{"swatches" if is_color else "pills"}">{btns}</div></div>'
        v0 = p["variants"][0]
        cmp = compare(p)
        related = [x for x in C[main]["products"] if x != h and x in P and available(P[x])][:4]
        if len(related) < 4:
            related += [x for x in C["all-products"]["products"] if x not in related and x != h and x in P and available(P[x])][:4 - len(related)]
        is_peeler = h in C["egg-peelers"]["products"] or "peeler" in p["title"].lower()
        body = f'''<div class="wrap"><nav class="crumbs pcrumbs" aria-label="Breadcrumb"><a href="{href('index.html', root)}">Home</a> / <a href="{href(f'collections/{main}.html', root)}">{e(C[main]["title"])}</a> / <span>{e(short_title(p["title"]))}</span></nav></div>
<section class="pdp"><div class="wrap pdp-in">
<div class="gallery"><div class="gal-main"><img src="{href(imgs[0], root)}" alt="{e(p['title'])}" data-main></div>
{f'<div class="thumbs">{gallery}</div>' if len(imgs) > 1 else ''}</div>
<div class="buy" data-product='{e(json.dumps(variants))}'>
<span class="eyebrow">{e(C[main]["title"])}</span>
<h1>{e(short_title(p["title"]))}</h1>
<p class="pprice"><span data-price>{money(v0["price"])}</span> <s data-compare>{cmp}</s></p>
{opts}
<div class="buy-row"><div class="qty"><button type="button" data-q="-1" aria-label="Fewer">−</button><input type="number" min="1" value="1" aria-label="Quantity" data-qty><button type="button" data-q="1" aria-label="More">+</button></div>
<button class="btn pri grow" type="button" data-buy>{"Add to cart" if available(p) else "Sold out"}</button></div>
<a class="buynow" href="#" data-buynow>Buy it now {ICON['arrow']}</a>
<ul class="mini-perks"><li>{ICON['truck']}Free shipping in the US</li><li>{ICON['clock']}Ships today if ordered by 2pm EST</li><li>{ICON['heart']}30-day money-back guarantee</li></ul>
<div class="prose pdesc">{p["body"] or ""}</div>
{faq(PEELER_FAQ) if is_peeler else ''}
</div></div></section>
<section class="sec"><div class="wrap"><div class="sec-head row"><div><span class="eyebrow">You may also like</span><h2>More from the Negg® kitchen</h2></div></div>{grid(related, root)}</div></section>
{perks_band(root)}'''
        ld = {"@context": "https://schema.org", "@type": "Product", "name": p["title"], "image": f"{SITE}/{imgs[0]}",
              "description": plain(p["body"])[:500], "brand": {"@type": "Brand", "name": "Negg"},
              "offers": {"@type": "Offer", "priceCurrency": "USD", "price": v0["price"], "url": f"{SITE}/products/{h}",
                         "availability": "https://schema.org/" + ("InStock" if available(p) else "OutOfStock")}}
        frame(f"products/{h}.html", f"{short_title(p['title'])} | Negg Egg Products", excerpt(p["body"], 155) or p["title"], body, "shop",
              og_img=imgs[0], extra_head=f'<script type="application/ld+json">{json.dumps(ld)}</script>\n')

# ---- blogs ----------------------------------------------------------------------------------
def build_blogs():
    for b in BLOG_ORDER:
        root = "../"
        arts = sorted([a for a in A if a["blog"] == b], key=lambda a: a["date"] or "0", reverse=True)
        name, blurb = BLOG_NAMES[b]
        tabs = "".join(f'<a class="chip{" on" if k == b else ""}" href="{href(f"blogs/{k}.html", root)}">{e(BLOG_NAMES[k][0])}</a>' for k in BLOG_ORDER)
        lead = f'<div class="lead-art">{acard(arts[0], root, True)}</div>' if arts else ""
        body = hero_band("The Negg® blog", e(name), e(blurb), None, root, "band-blog")
        body += f'''<section class="sec"><div class="wrap"><div class="chips">{tabs}</div>{lead}
<div class="agrid">{"".join(acard(a, root) for a in arts[1:])}</div></div></section>{cta_peeler(root)}'''
        frame(f"blogs/{b}.html", f"{name} | Negg Egg Products", blurb, body, "recipes" if b == "easy-fast-fun" else "blog")
    for a in A:
        root = "../../"
        b = a["blog"]
        name = BLOG_NAMES.get(b, (b, ""))[0]
        vids = "".join(yt(v, a["title"]) for v in a["youtube"])
        bodyhtml = re.sub(r'<iframe[^>]*youtube[^>]*></iframe>', "", a["body"])
        bodyhtml = re.sub(r"<(/?)h1>", r"<\1h2>", bodyhtml)
        more = [x for x in A if x["blog"] == b and x is not a and x["image"]][:3]
        img = f'<figure class="art-hero"><img src="{href(a["image"], root)}" alt=""></figure>' if a["image"] else ""
        meta = " · ".join(x for x in [a["author"] and f"By {e(a['author'])}", fdate(a["date"])] if x)
        body = f'''<article class="article"><div class="wrap narrow">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{href('index.html', root)}">Home</a> / <a href="{href(f'blogs/{b}.html', root)}">{e(name)}</a></nav>
<h1>{e(a["title"])}</h1>{f'<p class="meta">{meta}</p>' if meta else ''}</div>
<div class="wrap mid">{img}</div>
<div class="wrap narrow"><div class="prose">{vids}{bodyhtml}</div>
<aside class="art-shop"><img src="{href('assets/hero/negg-red.webp', root)}" alt=""><div><strong>Peel it with a Negg®</strong><span>A perfectly peeled hard-boiled egg in a few shakes.</span></div><a class="btn pri" href="{href('products/the-negg-the-worlds-greatest-boiled-egg-peeler.html', root)}">Shop · $17.95</a></aside>
</div></article>
{f'<section class="sec"><div class="wrap"><div class="sec-head row"><div><span class="eyebrow">More from {e(name)}</span><h2>Keep reading</h2></div><a class="link" href="{href(f"blogs/{b}.html", root)}">See all {ICON["arrow"]}</a></div><div class="agrid three">{"".join(acard(x, root) for x in more)}</div></div></section>' if more else ''}'''
        frame(f"blogs/{b}/{a['handle']}.html", f"{a['title']} | Negg Egg Products", excerpt(a["body"], 155) or a["title"], body,
              "recipes" if b == "easy-fast-fun" else "blog", og_img=a["image"] or "assets/hero/negg-red.webp")

# ---- info pages -----------------------------------------------------------------------------
def page(slug, eyebrow, h1, lede, inner, desc=None, active=""):
    root = "../"
    body = hero_band(eyebrow, h1, lede, None, root) + f'<section class="sec page"><div class="wrap">{inner}</div></section>'
    frame(f"pages/{slug}.html", f"{plain(h1)} | Negg Egg Products", desc or plain(lede) or plain(h1), body, active)

def clean_page_body(h):
    h = re.sub(r"(?s)^.*?</ul>\s*</div>\s*</div></div>", "", h, count=1)  # breadcrumb block
    h = re.sub(r"(?s)<h1>.*?</h1>", "", h)
    h = re.sub(r"</?div>", "\n", h)
    h = re.sub(r"\n\s*\n+", "\n", h)
    return h.strip()

def press_items():
    h = clean_page_body(D["pages"]["more-reviews-of-negg"]["body"])
    h = re.sub(r"</?(strong|em|span|p|b)>", "", h)
    h = re.sub(r"<br>\s*(</a>)", r"\1<br>", h)
    parts = re.split(r"<br>|\n", h)
    items = []
    for part in parts:
        t = html.unescape(plain(part))
        if not t or t in ("-", "–"): continue
        link = re.search(r'href="([^"]+)"', html.unescape(html.unescape(part)))
        if items and (re.fullmatch(r"\(?[A-Z][a-z]+ \d{0,2},? ?\d{4}\)?\.?", t) or not items[-1]["done"]):
            items[-1]["text"] += " " + t
            if link and not items[-1]["link"]: items[-1]["link"] = link.group(1)
        else:
            items.append({"text": t, "link": link.group(1) if link else None, "done": False})
        items[-1]["done"] = bool(re.search(r"\d{4}\)?\.?\s*$|– .*\d{4}$", items[-1]["text"]))
    return items

def build_pages():
    pg = D["pages"]
    # FAQ
    faqs = [("How much water should I put in the Negg®?", "A 1/4 cup of water will do the trick. Just fill the bottom cap to the rim."),
            ("Why did my egg disintegrate after I shook the Negg®?", "Add a little more water. If your egg broke during the cooking process, the structure of the egg has been compromised and it will break up in the Negg®. It is possible to just shake too hard. You big Cross-Fit guys have to dial it back a bit. Just ask my grandson who pulverized his first egg."),
            ("Why is the shell cracked all over but the egg not sliding out?", "Sometimes, but not often, we run into a reluctant peeler. Just rolling the eggs between your fingers will release the membrane and split it so the egg can escape. Boiled eggs will take quite a bit of abuse, but the shaking can be overdone as well."),
            ("I peeled 4 dozen eggs perfectly, but then in a new dozen had some that were reluctant to peel.", "Every once in a while, we run into what we call the “reluctant peeler.” The Negg® is effective 95% of the time. Those few can usually be coaxed out of the shell by rolling the egg between your fingers. You will be able to see the membrane come away from the egg white, and the membrane will break allowing the egg to escape."),
            ("Is there a recommended recipe for boiling eggs to be Negg® shelled?", "Everyone has their own recipe, but after experimenting with countless recipes, we have a few guidelines. Start the eggs in boiling water. Boil for 12 minutes (large eggs), and then plunge into an ice bath to stop the cooking."),
            ("Why do you call this the Negg®?", "There was no word for a peeled hard-boiled egg, so we decided to make one up. Negg® stands for naked egg."),
            ("How many shakes do I need?", "It varies. 12 shakes is not unusual. As you use the Negg® you will begin to feel the difference in the shaking. The first few shakes will give a sharp sound and feel and then as the shell releases it becomes more of a thud. When you see the white come through the shell, you know you are done.")]
    page("faqs", "Help", "Frequently asked questions", "Everything people ask us about the Negg®.",
         f'''<div class="two"><div>{faq(faqs).replace('<details>', '<details open>', 1)}</div>
<aside class="side-card"><h3>Still stuck?</h3><p>Most customers have no trouble, but if you do, call us and we'll get it working for you.</p>
<p><a href="{TEL}">{ICON['phone']} {PHONE}</a><br><a href="mailto:{EMAIL}">{ICON['mail']} {EMAIL}</a></p>
<a class="btn ghost" href="{{{{ROOT}}}}pages/perfect-hard-boiled-eggs.html">How to boil the perfect egg</a></aside></div>''')
    # Contact
    form = f'''<form class="form" name="contact" method="POST" data-netlify="true" netlify-honeypot="bot-field" data-mailto="{EMAIL}" data-subject="Message from neggmaker.com">
<input type="hidden" name="form-name" value="contact"><p class="hp" aria-hidden="true"><label>Leave this empty <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>
<label class="fld"><span>Name *</span><input name="name" data-label="Name" required autocomplete="name"></label>
<label class="fld"><span>Email *</span><input name="email" type="email" data-label="Email" required autocomplete="email"></label>
<label class="fld"><span>Phone</span><input name="phone" type="tel" data-label="Phone" autocomplete="tel"></label>
<label class="fld"><span>Order number</span><input name="order" data-label="Order number"></label>
<label class="fld wide"><span>Message *</span><textarea name="message" rows="5" data-label="Message" required></textarea></label>
<div class="fsub"><button class="btn pri" type="submit">Send message</button><small>We usually reply within one business day.</small></div>
<p class="sent ok" hidden>Thank you! Your message is on its way to the Negg® Head Team.</p>
<p class="sent mail" hidden>Your email app should have opened with your message ready to send. If it didn't, email us at <a href="mailto:{EMAIL}">{EMAIL}</a>.</p></form>'''
    page("contact-us", "Contact", "Get in touch", "We enjoy hearing your comments and suggestions, so please do reach out. We are always looking for “a better way.”",
         f'''<div class="two"><div class="card-box"><h2>Send us a note</h2>{form}</div>
<aside class="side-card"><h3>The Negg® Head Team</h3>
<p><a href="{TEL}">{ICON['phone']} {PHONE}</a></p><p><a href="mailto:{EMAIL}">{ICON['mail']} {EMAIL}</a></p>
<p class="addr">{ICON['pin']}<span>{'<br>'.join(ADDRESS)}</span></p>
<p class="fine">Wholesale? See <a href="{{{{ROOT}}}}pages/wholesale-inquiries.html">wholesale ordering</a>.</p></aside></div>''')
    # Wholesale
    page("wholesale-inquiries", "For retailers", "Wholesale ordering", "Carry the Negg® and our deviled egg seasonings in your store.",
         f'''<div class="steps-list">
<div class="sl"><span class="num">1</span><h3>Send us two documents</h3><p>Email a State Issued Resale Certificate and a completed Customer Set Up Form to <a href="mailto:{WHOLESALE_EMAIL}">{WHOLESALE_EMAIL}</a>.</p><a class="btn ghost" href="{{{{ROOT}}}}assets/brand/customer-setup.pdf" download>Download the set up form (PDF)</a></div>
<div class="sl"><span class="num">2</span><h3>Talk to Sheila</h3><p>Interested in opening a wholesale account, or have questions about our products? Call Sheila Torgan at <a href="{TEL}">{PHONE}</a>.</p></div>
<div class="sl"><span class="num">3</span><h3>Or order on Faire</h3><p>You may also order through our distribution partner, Faire.com.</p><a class="btn ghost" href="{FAIRE}" target="_blank" rel="noopener">Shop Negg® on Faire ↗</a></div></div>''')
    # Perfect hard boiled eggs
    steps = ["<strong>Boil</strong> enough water in a pot to cover your eggs plus one more inch.", "After the water comes to a boil, place your eggs in the boiling water.",
             "Once the eggs come back to a boil, cook 11 minutes (large eggs).", "Fill a bowl with ice water.", "Place the eggs in the ice bath for 5 minutes, then peel with the Negg® Egg Peeler!"]
    page("perfect-hard-boiled-eggs", "Recipe", "Perfect hard-boiled eggs, every time", "Total time: 20 minutes. Five steps, then a few shakes.",
         f'''<div class="two"><div>{yt("qivS5QEs1Ys", "Perfectly cooked hard boiled eggs")}</div>
<div class="recipe"><h2>Perfectly cooked hard-boiled eggs</h2><ol class="rsteps">{"".join(f"<li>{s}</li>" for s in steps)}</ol>
<a class="btn pri" href="{{{{ROOT}}}}products/the-negg-the-worlds-greatest-boiled-egg-peeler.html">Get the Negg® · $17.95</a></div></div>''')
    # Bonnie's kitchen
    recipes = sorted([a for a in A if a["blog"] == "easy-fast-fun" and a["image"]], key=lambda a: a["date"] or "", reverse=True)
    avocado = ["12 hard-cooked eggs, peeled", "1/2 cup mayonnaise", "1 1/2 teaspoons white wine vinegar", "1 1/2 teaspoons Dijon mustard", "1/8 teaspoon kosher salt",
               "Dash of hot sauce", "1 1/2 ripe avocados", "3 3/4 teaspoons fresh lime juice", "1 teaspoon dried tarragon", "Salt & pepper to taste", "Fresh flat-leaf parsley leaves"]
    page("bonnieskitchen", "#BonniesKitchen", "Welcome to Bonnie's Kitchen",
         "You've seen Bonnie on HSN demonstrating how the Negg® is the #1 selling egg peeler in the world. Now she invites you into her own kitchen to share her favorite recipes and kitchen tricks.",
         f'''<div class="two"><div>{yt("A1H3s9bhNoo", "Avocado Tarragon Deviled Eggs")}<img class="welcome" src="{{{{ROOT}}}}assets/brand/welcome.webp" alt="Bonnie in her kitchen" loading="lazy"></div>
<div class="recipe"><span class="eyebrow">Latest recipe</span><h2>Avocado Tarragon Deviled Eggs</h2>
<h3>Ingredients</h3><ul class="ing">{"".join(f"<li>{e(i)}</li>" for i in avocado)}</ul>
<h3>Method</h3><ol class="rsteps"><li>Slice eggs in half lengthwise, and carefully remove yolks, keeping egg whites intact. Grate egg yolks using small holes of a box grater.</li>
<li>Mash together yolks, mayonnaise, and next 3 ingredients. Add hot sauce, if desired. Mash together avocados and lime juice.</li>
<li>Stir avocado mixture and tarragon into yolk mixture. Add salt and pepper to taste.</li><li>Spoon or pipe yolk mixture into egg white halves. Top with desired amount of parsley leaves.</li></ol>
<a class="btn pri" href="{{{{ROOT}}}}products/the-negg-the-worlds-greatest-boiled-egg-peeler.html">Featured: the Negg® · $17.95</a></div></div>
<div class="sec-head row tight"><div><h2>More from Bonnie's Kitchen</h2></div><a class="link" href="{{{{ROOT}}}}blogs/easy-fast-fun.html">All recipes {ICON['arrow']}</a></div>
<div class="agrid">{"".join(acard(a, "{{ROOT}}") for a in recipes[:8])}</div>''')
    # Press
    items = press_items()
    li = "".join("<li>" + (f'<a href="{e(i["link"])}">{e(i["text"])}</a>' if i["link"] else e(i["text"])) + "</li>" for i in items)
    page("more-reviews-of-negg", "Press", "In the news", "The Negg® has been featured by TODAY, Allrecipes, Taste of Home, HuffPost, PopSugar, Delish and many more.",
         f'<ul class="press-list">{li}</ul>')
    ed = re.findall(r'src="\{\{ROOT\}\}([^"]+)"', pg["elite-daily"]["body"])
    ed_img = ed[0] if ed else ""
    page("elite-daily", "Press", "Elite Daily",
         "The Negg® was named in Elite Daily's “If Cool & Clever Had A Baby, It'd Be These 52 Things.”",
         f'''<div class="narrow-box"><img src="{{{{ROOT}}}}{ed_img}" alt="Elite Daily: If Cool and Clever Had a Baby" loading="lazy">
<p><a class="btn ghost" href="https://www.elitedaily.com/p/if-cool-clever-had-a-baby-itd-be-these-52-things-81023432" target="_blank" rel="noopener">Read the full article ↗</a></p></div>''')
    # Buy page (video landing)
    vid = next((a["youtube"][0] for a in A if a["handle"] == "how-to-use-the-negg" and a["youtube"]), "5PymCcGa3CU")
    page("buy-your-negg-egg-peeler-today", "See it in action", "Make peeling hard-boiled eggs easy, fast and fun",
         "See the egg peeler in action now.",
         f'''<div class="two"><div>{yt(vid, "How to use the Negg")}</div><div>{grid(["the-negg-the-worlds-greatest-boiled-egg-peeler", "negg-two-pack"], "{{ROOT}}", "two-up")}</div></div>''')
    # Patent
    page("the-negg-patent", "Intellectual property", "Patent information", "",
         '''<div class="prose narrow-box"><p>The Negg® is protected under <strong>US Patent #9,968,211</strong>. Authentic Negg® branded products are only made in the USA.</p>
<p>Negg® is a Registered Trademark of Airigan Solutions, LLC #5,142,630.</p>
<p>All imagery including but not limited to photographs, video, likenesses are property of Airigan Solutions and protected under copyright. Use of any material without the express written consent is strictly prohibited and may be subject to legal action.</p>
<p><a href="{{ROOT}}blogs/how-to/a-simple-way-to-weed-out-a-knock-off-product.html">How to spot a knock-off product →</a></p></div>''', "The Negg® is protected under US Patent #9,968,211.")
    # Returns
    page("return-policy", "Help", "Returns", "If you're not completely satisfied with your purchase, return it for a replacement or full refund within 30 days of the delivery date.",
         f'''<div class="two"><div class="prose">
<p>Most customers have no trouble, but if you are one of the few that do, we urge you to call us, so we can try and get this working properly for you: <a href="{TEL}">{PHONE}</a> or email us directly at <a href="mailto:{EMAIL}">{EMAIL}</a>. We know it works, and want everyone to have a good experience.</p>
<h2>Return instructions</h2><ol><li><strong>Pack up the product.</strong> Pack all items securely and include the packing list that was sent with the order.</li>
<li><strong>Apply the return label.</strong> Attach the return address label on the outside of the package being returned.</li>
<li><strong>Ship the package.</strong> Take the package to an authorized ship center, USPS, FedEx or UPS.</li></ol>
<h2>Refund information</h2><p>Once we receive the merchandise, it will be inspected to make sure it meets quality standards. Airigan Solutions, LLC reserves the right to deny refund for returned merchandise which appears to be excessively used or abused.</p>
<p>The refund will be issued in either check or credit format based on the original purchase once the return has been processed at our facility. It can take up to 4 weeks for your refund to be processed. Note that the original shipping and handling costs will not be refunded.</p>
<p>We regret that if you are out of the 30 day window for returns, we cannot accept your return.</p></div>
<aside class="side-card"><h3>Return mailing address</h3><p class="addr">{ICON['pin']}<span>Airigan Solutions, LLC<br>THE NEGG MAKER – Returns<br>107 John Street, Suite 1-C<br>Southport, CT 06890</span></p></aside></div>''')
    for slug, h1 in [("privacy-policy", "Privacy policy"), ("terms-and-conditions", "Terms and conditions")]:
        b = clean_page_body(pg[slug]["body"])
        b = re.sub(r"<h1>|</h1>", "", b)
        page(slug, "Legal", h1, "", f'<div class="prose narrow-box legal">{b}</div>')

# ---- cart & 404 -----------------------------------------------------------------------------
def build_misc():
    body = hero_band("", "Your cart", "", None, "") + f'''<section class="sec"><div class="wrap cart-page">
<div class="cart-lines" data-cart-page></div>
<aside class="side-card cart-sum"><div class="subtotal"><span>Subtotal</span><strong data-subtotal>$0.00</strong></div>
<p class="fine">Free shipping within the US. Taxes are calculated at checkout.</p>
<a class="btn pri wide checkout" href="{SHOP}/cart">Check out securely</a>
<a class="link" href="collections/all-products.html">Keep shopping {ICON['arrow']}</a></aside></div></section>'''
    frame("cart.html", "Your cart | Negg Egg Products", "Your Negg cart.", body)
    body = f'''<section class="band nf"><div class="wrap"><span class="eyebrow">404</span><h1>This page cracked.</h1>
<p class="lede">We couldn't find that page. Try the shop or the recipes instead.</p>
<div class="btnrow"><a class="btn pri" href="/collections/all-products">Shop all products</a><a class="btn ghost" href="/blogs/easy-fast-fun">Browse recipes</a></div></div></section>'''
    frame("404.html", "Page not found | Negg Egg Products", "Page not found.", body)

def build_catalog():
    cat = {}
    for p in D["products"]:
        for v in p["variants"]:
            cat[v["id"]] = {"t": short_title(p["title"]), "v": "" if v["title"] == "Default Title" else v["title"], "p": float(v["price"]),
                            "i": v["image"] or (p["images"][0] if p["images"] else ""), "u": f"products/{p['handle']}.html", "a": v["available"]}
    os.makedirs(os.path.join(ROOT, "assets/js"), exist_ok=True)
    open(os.path.join(ROOT, "assets/js/catalog.js"), "w").write("window.CATALOG=" + json.dumps(cat, separators=(",", ":")) + ";\n")

_vers = {}
def ver(path):
    """A short hash of a built file, added to its address so browsers fetch it again whenever it changes
    (netlify.toml lets them cache /assets/ for a week)."""
    if path not in _vers:
        _vers[path] = hashlib.sha1(open(os.path.join(ROOT, path), "rb").read()).hexdigest()[:8]
    return _vers[path]

def build_sitemap():
    urls = "".join(f"<url><loc>{SITE}/{quote(p[:-5]) if p != 'index.html' else ''}</loc></url>" for p in PAGES if p not in ("404.html", "cart.html", "collections/all.html"))
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nDisallow: /cart\nSitemap: {SITE}/sitemap.xml\n")

if __name__ == "__main__":
    for d in ("products", "collections", "blogs", "pages"):
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
    os.makedirs(os.path.join(ROOT, "assets/css"), exist_ok=True)
    shutil.copy(os.path.join(SRC, "styles.css"), os.path.join(ROOT, "assets/css/styles.css"))
    shutil.copy(os.path.join(SRC, "app.js"), os.path.join(ROOT, "assets/js/app.js")) if os.path.exists(os.path.join(ROOT, "assets/js")) else None
    build_catalog()
    shutil.copy(os.path.join(SRC, "app.js"), os.path.join(ROOT, "assets/js/app.js"))
    build_home(); build_collections(); build_products(); build_blogs(); build_pages(); build_misc(); build_sitemap()
    print(len(PAGES), "pages")
