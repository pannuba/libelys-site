let allProducts = [];

async function init() {
  const res = await fetch('data/products.json');
  allProducts = await res.json();
  applyFilters();
}

function slugify(text) {
  return String(text || '')
    .normalize('NFKD')
    .replace(/[^\x00-\x7F]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '') || 'articolo';
}

function applyFilters() {
  const query = document.getElementById('search').value.trim().toLowerCase();
  const size = document.getElementById('size-filter').value; // e.g. "" or "S"
  const sort = document.getElementById('sort').value;        // "newest" | "price-asc" | "price-desc"

  let results = allProducts.filter(p => {
    const matchesText =
      !query ||
      p.title.toLowerCase().includes(query) ||
      p.description.toLowerCase().includes(query) ||
      p.category.toLowerCase().includes(query);

    const matchesSize = !size || p.sizes.includes(size);

    return matchesText && matchesSize;
  });

  if (sort === 'price-asc') {
    results.sort((a, b) => a.price - b.price);
  } else if (sort === 'price-desc') {
    results.sort((a, b) => b.price - a.price);
  } else {
    results.sort((a, b) => new Date(b.dateAdded) - new Date(a.dateAdded));
  }

  renderCards(results);
}

function renderCards(products) {
  const grid = document.getElementById('catalog-grid');
  grid.innerHTML = '';

  if (products.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'catalog-empty';
    empty.textContent = 'Nessun capo trovato.';
    grid.appendChild(empty);
    return;
  }

  for (const p of products) {
    const slug = slugify(p.title);

    const card = document.createElement('article');
    card.className = 'product-card';

    const link = document.createElement('a');
    link.className = 'product-card-link';
    link.href = `articolo/${slug}.html`;

    const img = document.createElement('img');
    img.src = p.image;
    img.alt = p.alt || p.title;
    img.loading = 'lazy';

    const body = document.createElement('div');
    body.className = 'product-info';

    const title = document.createElement('h2');
    title.textContent = p.title;

    const price = document.createElement('p');
    price.className = 'product-price';
    price.textContent = `€${Number(p.price).toFixed(2)}`;

    const desc = document.createElement('p');
    desc.className = 'product-description';
    desc.textContent = p.description;

    const sizes = document.createElement('p');
    sizes.className = 'product-sizes';
    sizes.textContent = `Taglie: ${p.sizes.join(', ')}`;

    body.append(title, price, desc, sizes);
    link.append(img, body);
    card.append(link);
    grid.appendChild(card);
  }
}

document.getElementById('search').addEventListener('input', applyFilters);
document.getElementById('size-filter').addEventListener('change', applyFilters);
document.getElementById('sort').addEventListener('change', applyFilters);

init();