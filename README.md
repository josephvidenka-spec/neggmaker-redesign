# Negg egg products website redesign

A redesign of neggmaker.com with a clean, Apple-style look, built from the Negg's own products, photos, recipes and text.

The home page opens with a scroll-scrubbed film made in Higgsfield (Seedance 2.5, image-to-video from the red Negg photo): held slanted, the Negg shakes up and down with the egg bouncing and water splashing inside, the shell cracks and breaks away, the cap pops off, the peeled egg rises out while the shell falls, and the Negg straightens as the cap comes off and then falls off the screen, leaving the egg. The source clip is `media/negg-peel.mp4`.

## Pages
Every page keeps its Shopify address, so existing links and Google results keep working (most hosts serve `/products/x` from `products/x.html`).

| Pages | Files |
|---|---|
| Home | `index.html` |
| Shop and 7 categories | `collections/*.html` |
| 30 products | `products/*.html` |
| 5 blogs, 78 recipes and posts | `blogs/*.html`, `blogs/*/*.html` |
| FAQ, contact, wholesale, press, Bonnie's Kitchen, how to boil an egg, patent, returns, privacy, terms | `pages/*.html` |
| Cart, 404 | `cart.html`, `404.html` |

## Buying
The cart lives in the visitor's browser. **Check out** sends the items to the store's existing Shopify checkout (`https://neggmaker.com/cart/<item>:<qty>,...`), so payments, orders, shipping and inventory stay in Shopify.

If this site takes over the neggmaker.com address, point `SHOP` in `src/build.py` at the Shopify store's other domain (for example `https://theneggeggproducts.myshopify.com`) and rebuild.

## Editing
Pages are generated. Change the sources in `src/`, then run:

    python3 src/build.py

- `src/build.py`: page layouts, menu, footer, settings (phone, email, shipping banner)
- `src/data.json`: products, recipes and page text gathered from the current store
- `src/styles.css`, `src/app.js`: design, cart, product options, home page animations
- `src/gather.py`: re-collects content and images from the live store
- `src/make_frames.py`: turns `media/negg-peel.mp4` into the 121 scroll frames in `assets/anim/frames/`, flattening the clip's gray vignette to the page's #f5f5f7 so it has no visible edge. Run `src/build.py` afterwards.

Prices and products in `src/data.json` are a snapshot. To refresh them, download the store's pages again and run `src/gather.py`.
