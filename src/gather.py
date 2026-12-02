"""Collect Negg content from the live Shopify store into src/data.json and
download every image it uses into assets/img/. Run: python3 src/gather.py RAW_DIR
RAW_DIR holds the downloaded pages (index.html, products.json, pages/, articles/, blogs/*.atom)."""
import json, re, os, sys, html, hashlib, urllib.request, concurrent.futures as cf
RAW = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'assets', 'img')
os.makedirs(IMG, exist_ok=True)
want = {}  # url -> local name

def local(url, maxw=None):
    if not url: return None
    if url.startswith('//'): url = 'https:' + url
    url = url.replace('http://', 'https://')
    base = url.split('?')[0]
    base = re.sub(r'_(\d+x\d*|\d*x\d+)(@2x)?(?=\.\w+$)', '', base)  # strip Shopify size suffix
    name = re.sub(r'[^A-Za-z0-9._-]', '-', base.rsplit('/', 1)[-1])
    stem, ext = os.path.splitext(name)
    name = f"{stem[:60]}-{hashlib.md5(base.encode()).hexdigest()[:6]}{ext.lower()}"
    want[name] = base + ('?width=1600' if 'neggmaker.com/cdn' in base or 'cdn.shopify.com' in base else '')
    return 'assets/img/' + name

def fix_html(h):
    h = re.sub(r'(?is)<(script|style|iframe(?![^>]*youtube))[^>]*>.*?</\1>', '', h)
    h = re.sub(r'\sstyle="[^"]*"', '', h)
    h = re.sub(r'\s(class|id|data-[\w-]+|width|height)="[^"]*"', '', h)
    h = re.sub(r'<img[^>]*?src="([^"]+)"([^>]*)>', lambda m: '<img src="{{ROOT}}%s" alt="%s" loading="lazy">' % (
        local(m.group(1)), html.escape(html.unescape((re.search(r'alt="([^"]*)"', m.group(0)) or [None, ''])[1]))), h)
    h = re.sub(r'href="https?://(www\.)?neggmaker\.com/', 'href="/', h)
    h = re.sub(r'<p>\s*(&nbsp;| | )?\s*</p>', '', h)
    h = re.sub(r'<span>\s*</span>', '', h)
    return h.strip()

data = {'products': [], 'collections': [], 'articles': [], 'pages': {}, 'blogs': {}}

# Products and collections
for p in json.load(open(f'{RAW}/products.json'))['products']:
    data['products'].append({
        'handle': p['handle'], 'title': p['title'], 'type': p['product_type'],
        'body': fix_html(p['body_html'] or ''),
        'tags': p['tags'],
        'options': [o['name'] for o in p['options']],
        'variants': [{'id': v['id'], 'title': v['title'], 'price': v['price'],
                      'compare': v['compare_at_price'], 'available': v['available'],
                      'image': local(v['featured_image']['src']) if v.get('featured_image') else None}
                     for v in p['variants']],
        'images': [local(i['src']) for i in p['images']],
    })
for c in json.load(open(f'{RAW}/collections.json'))['collections']:
    members = json.load(open(f"{RAW}/coll_{c['handle']}.json"))['products']
    data['collections'].append({'handle': c['handle'], 'title': c['title'],
        'body': fix_html(c.get('body_html') or ''), 'products': [m['handle'] for m in members]})

# Blogs: dates/authors from feeds, content from article pages
meta = {}
for f in os.listdir(f'{RAW}/blogs'):
    s = open(f'{RAW}/blogs/{f}').read()
    blog = f[:-5]
    data['blogs'][blog] = html.unescape(re.search(r'<title>(.*?)</title>', s).group(1)).replace('Negg Egg Products - ', '')
    for e in re.findall(r'(?s)<entry>(.*?)</entry>', s):
        u = re.search(r'<id>(.*?)</id>', e).group(1)
        meta[u.rsplit('/blogs/', 1)[1]] = (re.search(r'<published>(.*?)</published>', e).group(1)[:10],
                                            html.unescape(re.search(r'(?s)<author>\s*<name>(.*?)</name>', e).group(1)))
for f in sorted(os.listdir(f'{RAW}/articles')):
    s = open(f'{RAW}/articles/{f}').read()
    blog, handle = f[:-5].split('__', 1)
    key = f'{blog}/{handle}'
    title = html.unescape(re.search(r'og:title" content="([^"]*)', s).group(1))
    m = re.search(r'(?s)<figure class="entry-media">\s*<img src="([^"]+)"', s)
    body = re.search(r'(?s)<div class="entry-content editor-content">(.*?)</div>\s*<div class="entry-footer', s)
    author = re.search(r'entry-author">by <a[^>]*>([^<]*)', s)
    date, a2 = meta.get(key, (None, None))
    yt = re.findall(r'youtube(?:-nocookie)?\.com/embed/([\w-]+)', body.group(1) if body else '')
    data['articles'].append({'blog': blog, 'handle': handle, 'title': title, 'date': date,
        'author': a2 or (author.group(1) if author else None),
        'image': local(m.group(1)) if m else None,
        'body': fix_html(body.group(1)) if body else '', 'youtube': yt})

def balanced_div(s, i):
    j = s.rfind('<div', 0, i); depth = 0
    for m in re.finditer(r'<(/?)div\b', s[j:]):
        depth += -1 if m.group(1) else 1
        if depth == 0: return s[j:j + m.end()]
    return s[j:]
for f in sorted(os.listdir(f'{RAW}/pages')):
    s = open(f'{RAW}/pages/{f}').read()
    block = balanced_div(s, s.find('page-content"'))
    block = re.sub(r'(?s)<form.*?</form>', '', block)
    title = html.unescape(re.search(r'og:title" content="([^"]*)', s).group(1))
    yt = re.findall(r'youtube(?:-nocookie)?\.com/embed/([\w-]+)', block)
    data['pages'][f[:-5]] = {'title': title, 'body': fix_html(block), 'youtube': yt}

json.dump(data, open(os.path.join(ROOT, 'src', 'data.json'), 'w'), indent=1, ensure_ascii=False)

def get(item):
    name, url = item
    path = os.path.join(IMG, name)
    if os.path.exists(path): return None
    for u in (url, url.split('?')[0]):
        try:
            req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
            open(path, 'wb').write(urllib.request.urlopen(req, timeout=60).read()); return None
        except Exception as e: err = f'{u}: {e}'
    return err
with cf.ThreadPoolExecutor(8) as ex:
    for r in ex.map(get, want.items()):
        if r: print('FAIL', r)
print(len(data['products']), 'products', len(data['articles']), 'articles', len(want), 'images')
