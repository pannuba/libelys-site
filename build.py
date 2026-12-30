import html
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

SITE_URL = "https://libelys.it"
ROOT = Path(".")
DATA = ROOT / "data"
OUT = ROOT / "_site"
EXCLUDE = {".git", ".github", "_site", "build.py", "articolo-template.html", ".pages.yml"}


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return text or "prodotto"


def clean_meta(text: str, max_len: int = 155) -> str:
    one_line = " ".join(text.split())
    if len(one_line) <= max_len:
        return one_line
    return one_line[: max_len - 1].rsplit(" ", 1)[0] + "…"


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # Copy existing static files (index.html, catalog.html, CSS, JS, images, CNAME, etc.)
    for item in ROOT.iterdir():
        if item.name in EXCLUDE:
            continue
        dest = OUT / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)

    template = (ROOT / "articolo-template.html").read_text(encoding="utf-8")
    raw_data = json.loads((DATA / "products.json").read_text(encoding="utf-8"))

    # Supports either a top-level list [...] or {"products": [...]}
    products = raw_data if isinstance(raw_data, list) else raw_data.get("products", [])

    products_dir = OUT / "articolo"
    products_dir.mkdir(exist_ok=True)

    seen_ids = set()
    sitemap_urls = [
        f"{SITE_URL}/",
        f"{SITE_URL}/collezione.html",
    ]

    for p in products:
        title = str(p["title"]).strip()
        raw_id = str(p.get("id") or slugify(title)).strip()
        slug = slugify(raw_id)

        if slug in seen_ids:
            print(f"ERROR: Duplicate product id '{slug}' found in products.json", file=sys.stderr)
            sys.exit(1)
        seen_ids.add(slug)

        brand = str(p.get("brand", "")).strip()
        colours_list = p.get("colours") or []
        colours_text = ", ".join(str(c) for c in colours_list) if colours_list else "—"        
        price_num = float(p["price"])
        price_str = f"{price_num:.2f}"
        description = str(p.get("description", "")).strip()
        category = str(p.get("category", "")).strip()
        sizes_list = p.get("sizes") or []
        sizes_text = ", ".join(str(s) for s in sizes_list) if sizes_list else "—"
        alt_text = str(p.get("alt") or title).strip()

        # Normalize image path (handles both "images/..." and "/images/...")
        img_path = str(p["image"]).lstrip("/")
        image_src = f"/{img_path}"
        image_url = f"{SITE_URL}/{img_path}"

        date_added = str(p.get("dateAdded", "")).strip()
        page_url = f"{SITE_URL}/articolo/{slug}.html"
        sitemap_urls.append(page_url)

        # Schema.org Product JSON-LD linked to your homepage #store
        product_schema = {
            "@context": "https://schema.org",
            "@type": "Product",
            "@id": f"{page_url}#product",
            "name": title,
            "description": description,
            "brand": {"@type": "Brand", "name": brand} if brand else None,
            "color": colours_text if colours_list else None,
            "image": image_url,
            "url": page_url,
            "category": category or None,
            "offers": {
                "@type": "Offer",
                "url": page_url,
                "price": price_str,
                "priceCurrency": "EUR",
                "availability": "https://schema.org/InStoreOnly",
                "seller": {
                    "@id": f"{SITE_URL}/#store"
                },
            },
        }
        # Remove empty optional fields
        product_schema = {k: v for k, v in product_schema.items() if v is not None}
        json_ld = json.dumps(product_schema, ensure_ascii=False, indent=2).replace("</", "<\\/")

        wa_msg = quote(f"Ciao! Vorrei informazioni su: {title} ({page_url})")

        replacements = {
            "{{TITLE}}": html.escape(title, quote=True),
            "{{META_DESCRIPTION}}": html.escape(clean_meta(description or title), quote=True),
            "{{DESCRIPTION}}": html.escape(description, quote=True),
            "{{PAGE_URL}}": html.escape(page_url, quote=True),
            "{{IMAGE_SRC}}": html.escape(image_src, quote=True),
            "{{IMAGE_URL}}": html.escape(image_url, quote=True),
            "{{IMAGE_ALT}}": html.escape(alt_text, quote=True),
            "{{PRICE_DISPLAY}}": price_str,
            "{{BRAND}}": html.escape(brand or "—", quote=True),
            "{{COLOURS}}": html.escape(colours_text, quote=True),
            "{{SIZES}}": html.escape(sizes_text, quote=True),
            "{{CATEGORY}}": html.escape(category or "—", quote=True),
            "{{WHATSAPP_TEXT}}": wa_msg,
            "{{JSON_LD}}": json_ld,
        }

        page_html = template
        for placeholder, value in replacements.items():
            page_html = page_html.replace(placeholder, value)

        (products_dir / f"{slug}.html").write_text(page_html, encoding="utf-8")

    # Generate sitemap.xml automatically
    sitemap_entries = "\n".join(
        f"  <url><loc>{html.escape(url, quote=True)}</loc></url>"
        for url in sitemap_urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{sitemap_entries}\n"
        "</urlset>\n"
    )
    (OUT / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    print(f"Built {len(products)} product pages and sitemap.xml")


if __name__ == "__main__":
    main()