import os, sqlite3, re, urllib.request, xml.etree.ElementTree as ET
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-before-launch')
DB = os.environ.get('DATABASE_PATH', 'store.db')
FEED_URL = os.environ.get('FEED_URL', '').strip()
print("FEED_URL задана:", bool(FEED_URL))


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT NOT NULL,
            phone TEXT NOT NULL, city TEXT NOT NULL, branch TEXT NOT NULL,
            items TEXT NOT NULL, total REAL NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')


def child_text(node, names):
    for name in names:
        el = node.find(name)
        if el is not None and el.text:
            return el.text.strip()
    return ''


def load_products():
    if not FEED_URL:
        return [], 'Посилання на XML-фід ще не додано.'
    try:
        req = urllib.request.Request(
            FEED_URL,
            headers={'User-Agent': 'DenisDropshipping/1.0'}
        )
        products = []
categories = {}

with urllib.request.urlopen(req, timeout=90) as response:
    for _, offer in ET.iterparse(response, events=('end',)):
        tag = offer.tag.split('}')[-1]

        if tag == 'category':
            categories[offer.get('id', '')] = (offer.text or '').strip()
            continue
            products = []
categories = {}

with urllib.request.urlopen(req, timeout=90) as response:
    for _, offer in ET.iterparse(response, events=('end',)):
        tag = offer.tag.split('}')[-1]

        if tag == 'category':
            categories[offer.get('id', '')] = (offer.text or '').strip()
            continue
                if tag != 'offer':
                    continue

                def get_text(names):
                    for child in offer:
                        if child.tag.split('}')[-1] in names and child.text:
                            return child.text.strip()
                    return ''
              products = []
categories = {}

with urllib.request.urlopen(req, timeout=90) as response:
    for _, offer in ET.iterparse(response, events=('end',)):
        tag = offer.tag.split('}')[-1]

        if tag == 'category':
            categories[offer.get('id', '')] = (offer.text or '').strip()
            continue
                if tag != 'offer':
                    continue

                def get_text(names):
                    for child in offer:
                        if child.tag.split('}')[-1] in names and child.text:
                            return child.text.strip()
                    return ''


                def get_text(names):
                    for child in offer:
                        if child.tag.split('}')[-1] in names and child.text:
                            return child.text.strip()
                    return ''

                name = get_text(['name_ua', 'name', 'title'])
                if not name:
                    name = offer.get('name', '')

                if name:
                    price_text = get_text(['price'])
                    try:
                        price = float(
                            re.sub(r'[^0-9.,]', '', price_text).replace(',', '.')
                        )
                    except ValueError:
                        price = 0

                    pictures = [
                        child.text.strip()
                        for child in offer
                        if child.tag.split('}')[-1] == 'picture' and child.text
                    ]

                    products.append({
                        'id': offer.get('id', str(len(products))),
                        'name': name,
                        'price': price,
                        'category': get_text(['categoryId', 'category']) or 'Інші товари',
                        'description': get_text(['description']),
                        'picture': pictures[0] if pictures else '',
                        'available': offer.get('available', 'true') != 'false'
                    })

                offer.clear()

        print("XML products loaded:", len(products))
        return products, None

    except Exception as exc:
        print("XML error:", repr(exc))
        return [], 'Не вдалося завантажити XML-фід. Перевірте посилання та доступність фіда.'


@app.route('/')
def home():
    products, error = load_products()
    q = request.args.get('q', '').strip().lower()
    category = request.args.get('category', '').strip()
    if q:
        products = [p for p in products if q in p['name'].lower() or q in p['description'].lower()]
    if category:
        products = [p for p in products if p['category'] == category]
    categories = sorted({p['category'] for p in products})
    return render_template('index.html', products=products[:120], categories=categories, error=error, q=request.args.get('q',''), selected=category)


@app.route('/order', methods=['POST'])
def order():
    customer = request.form.get('customer', '').strip()
    phone = request.form.get('phone', '').strip()
    city = request.form.get('city', '').strip()
    branch = request.form.get('branch', '').strip()
    items = request.form.get('items', '').strip()
    try:
        total = float(request.form.get('total', '0'))
    except ValueError:
        total = 0
    if not all([customer, phone, city, branch, items]) or total <= 0:
        flash('Заповніть усі поля замовлення.')
        return redirect(url_for('home'))
    with db() as con:
        cur = con.execute('INSERT INTO orders(customer,phone,city,branch,items,total) VALUES(?,?,?,?,?,?)',
                           (customer, phone, city, branch, items, total))
        order_id = cur.lastrowid
    return render_template('success.html', order_id=order_id)


@app.route('/admin/orders')
def admin_orders():
    # Protect this page with ADMIN_TOKEN in production.
    token = request.args.get('token', '')
    expected = os.environ.get('ADMIN_TOKEN', '')
    if not expected or token != expected:
        return 'Доступ заборонено', 403
    with db() as con:
        orders = con.execute('SELECT * FROM orders ORDER BY id DESC').fetchall()
    return render_template('orders.html', orders=orders)

init_db()
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=False)
