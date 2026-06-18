from flask import Flask, render_template, request, session, redirect, url_for, flash
from flask_session import Session
from datetime import datetime
import pymysql
pymysql.install_as_MySQLdb()
import MySQLdb
import os

# Konfigurasi koneksi ke MySQL database
app = Flask(__name__, template_folder='template')
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'fri036_espressocompany'

# Konfigurasi Flask-Session
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SECRET_KEY'] = 'supersecretkey'
Session(app)

# Inisialisasi koneksi
mysql = MySQLdb.connect(
    host=app.config['MYSQL_HOST'],
    user=app.config['MYSQL_USER'],
    passwd=app.config['MYSQL_PASSWORD'],
    db=app.config['MYSQL_DB'])

def get_db():
    global mysql
    try:
        mysql.ping(True)
    except Exception:
        mysql = MySQLdb.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            passwd=app.config['MYSQL_PASSWORD'],
            db=app.config['MYSQL_DB'])
    return mysql

@app.route('/')
def index():
    # Cek apakah session 'username' tersedia
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    # Form login, menyimpan username ke session
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        session['username'] = username  # Simpan session
        session['password'] = password  # Simpan session
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    # Logout dan hapus session
    session.pop('username', None)
    session.pop('password', None)
    return redirect(url_for('index'))

@app.route("/about")
def about():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('about.html')

@app.route("/dashboard")
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    db = get_db()
    cur = db.cursor()
    
    # Get total products
    cur.execute("SELECT COUNT(*) FROM product")
    total_products = cur.fetchone()[0]
    
    # Get total manufactures
    cur.execute("SELECT COUNT(*) FROM manufacture")
    total_manufactures = cur.fetchone()[0]
    
    cur.close()
    
    return render_template('dashboard.html', total_products=total_products, total_manufactures=total_manufactures)

@app.route("/alternative_location")
def alternative_location():
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cur = db.cursor()
    cur.execute("""
        SELECT id_location, alternative_label, address, province, price, latitude, longitude
        FROM alternative_location
    """)
    data = cur.fetchall()
    cur.close()

    return render_template('alternative_location.html', locations=data)


@app.route("/add_alternative_location", methods=['GET', 'POST'])
def add_alternative_location():
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        alternative_label = request.form['alternative_label']
        address = request.form['address']
        province = request.form['province']
        price = request.form['price']
        latitude = request.form['latitude']
        longitude = request.form['longitude']

        db = get_db()
        cur = db.cursor()
        cur.execute("""
            INSERT INTO alternative_location
            (alternative_label, address, province, price, latitude, longitude)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (alternative_label, address, province, price, latitude, longitude))
        db.commit()
        cur.close()

        flash('Alternative location added successfully!', 'success')
        return redirect(url_for('alternative_location'))

    return render_template('add_alternative_location.html')


@app.route("/edit_alternative_location/<int:id>", methods=['GET', 'POST'])
def edit_alternative_location(id):
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cur = db.cursor()

    if request.method == 'POST':
        alternative_label = request.form['alternative_label']
        address = request.form['address']
        province = request.form['province']
        price = request.form['price']
        latitude = request.form['latitude']
        longitude = request.form['longitude']

        cur.execute("""
            UPDATE alternative_location
            SET alternative_label=%s, address=%s, province=%s, price=%s, latitude=%s, longitude=%s
            WHERE id_location=%s
        """, (alternative_label, address, province, price, latitude, longitude, id))
        db.commit()
        cur.close()

        flash('Alternative location updated successfully!', 'success')
        return redirect(url_for('alternative_location'))

    cur.execute("""
        SELECT id_location, alternative_label, address, province, price, latitude, longitude
        FROM alternative_location
        WHERE id_location=%s
    """, (id,))
    data = cur.fetchone()
    cur.close()

    return render_template('edit_alternative_location.html', location=data)


@app.route("/delete_alternative_location/<int:id>")
def delete_alternative_location(id):
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cur = db.cursor()

    try:
        cur.execute("DELETE FROM alternative_location WHERE id_location=%s", (id,))
        db.commit()
        flash('Alternative location deleted successfully!', 'success')
    except Exception:
        flash('Failed to delete location. It might be referenced by warehouse.', 'danger')
    finally:
        cur.close()

    return redirect(url_for('alternative_location'))

@app.route("/warehouse")
def warehouse():
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cur = db.cursor()
    cur.execute("""
        SELECT w.id_warehouse, w.id_location, w.name, w.address, w.province, a.alternative_label
        FROM warehouse w
        INNER JOIN alternative_location a ON w.id_location = a.id_location
    """)
    data = cur.fetchall()
    cur.close()

    return render_template('warehouse.html', warehouses=data)


@app.route("/add_warehouse", methods=['GET', 'POST'])
def add_warehouse():
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()

    if request.method == 'POST':
        id_location = request.form['id_location']
        name = request.form['name']
        address = request.form['address']
        province = request.form['province']

        cur = db.cursor()
        cur.execute("""
            INSERT INTO warehouse
            (id_location, name, address, province)
            VALUES (%s, %s, %s, %s)
        """, (id_location, name, address, province))
        db.commit()
        cur.close()

        flash('Warehouse added successfully!', 'success')
        return redirect(url_for('warehouse'))

    cur = db.cursor()
    cur.execute("SELECT id_location, alternative_label FROM alternative_location")
    locations = cur.fetchall()
    cur.close()

    return render_template('add_warehouse.html', locations=locations)


@app.route("/edit_warehouse/<int:id>", methods=['GET', 'POST'])
def edit_warehouse(id):
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()

    if request.method == 'POST':
        id_location = request.form['id_location']
        name = request.form['name']
        address = request.form['address']
        province = request.form['province']

        cur = db.cursor()
        cur.execute("""
            UPDATE warehouse
            SET id_location=%s, name=%s, address=%s, province=%s
            WHERE id_warehouse=%s
        """, (id_location, name, address, province, id))
        db.commit()
        cur.close()

        flash('Warehouse updated successfully!', 'success')
        return redirect(url_for('warehouse'))

    cur = db.cursor()
    cur.execute("""
        SELECT id_warehouse, id_location, name, address, province
        FROM warehouse
        WHERE id_warehouse=%s
    """, (id,))
    ware = cur.fetchone()

    cur.execute("SELECT id_location, alternative_label FROM alternative_location")
    locations = cur.fetchall()
    cur.close()

    return render_template('edit_warehouse.html', warehouse=ware, locations=locations)


@app.route("/delete_warehouse/<int:id>")
def delete_warehouse(id):
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cur = db.cursor()

    try:
        cur.execute("DELETE FROM warehouse WHERE id_warehouse=%s", (id,))
        db.commit()
        flash('Warehouse deleted successfully!', 'success')
    except Exception:
        flash('Failed to delete warehouse. It might be referenced by manufacture.', 'danger')
    finally:
        cur.close()

    return redirect(url_for('warehouse'))

@app.route("/manufacture")
def manufacture():
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cur = db.cursor()
    cur.execute("""
        SELECT 
            m.id_manufacture,
            m.id_warehouse,
            w.name,
            m.manufacture_name,
            m.address,
            m.province
        FROM manufacture m
        INNER JOIN warehouse w ON m.id_warehouse = w.id_warehouse
    """)
    data = cur.fetchall()
    cur.close()

    return render_template('manufacture.html', manufactures=data)


@app.route("/add_manufacture", methods=['GET', 'POST'])
def add_manufacture():
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()

    if request.method == 'POST':
        id_warehouse = request.form['id_warehouse']
        manufacture_name = request.form['manufacture_name']
        address = request.form['address']
        province = request.form['province']

        cur = db.cursor()
        cur.execute("""
            INSERT INTO manufacture
            (id_warehouse, manufacture_name, address, province)
            VALUES (%s, %s, %s, %s)
        """, (id_warehouse, manufacture_name, address, province))
        db.commit()
        cur.close()

        flash('Manufacture added successfully!', 'success')
        return redirect(url_for('manufacture'))

    cur = db.cursor()
    cur.execute("SELECT id_warehouse, name FROM warehouse")
    warehouses = cur.fetchall()
    cur.close()

    return render_template('add_manufacture.html', warehouses=warehouses)


@app.route("/edit_manufacture/<int:id>", methods=['GET', 'POST'])
def edit_manufacture(id):
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()

    if request.method == 'POST':
        id_warehouse = request.form['id_warehouse']
        manufacture_name = request.form['manufacture_name']
        address = request.form['address']
        province = request.form['province']

        cur = db.cursor()
        cur.execute("""
            UPDATE manufacture
            SET id_warehouse=%s, manufacture_name=%s, address=%s, province=%s
            WHERE id_manufacture=%s
        """, (id_warehouse, manufacture_name, address, province, id))
        db.commit()
        cur.close()

        flash('Manufacture updated successfully!', 'success')
        return redirect(url_for('manufacture'))

    cur = db.cursor()
    cur.execute("""
        SELECT id_manufacture, id_warehouse, manufacture_name, address, province
        FROM manufacture
        WHERE id_manufacture=%s
    """, (id,))
    data = cur.fetchone()

    cur.execute("SELECT id_warehouse, name FROM warehouse")
    warehouses = cur.fetchall()
    cur.close()

    return render_template('edit_manufacture.html', manufacture=data, warehouses=warehouses)


@app.route("/delete_manufacture/<int:id>")
def delete_manufacture(id):
    if 'username' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cur = db.cursor()

    try:
        cur.execute("DELETE FROM manufacture WHERE id_manufacture=%s", (id,))
        db.commit()
        flash('Manufacture deleted successfully!', 'success')
    except Exception:
        flash('Failed to delete manufacture. It might be referenced by products.', 'danger')
    finally:
        cur.close()

    return redirect(url_for('manufacture'))

@app.route("/product")
@app.route("/products")
def product():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "SELECT p.id_product, p.name_product, p.description, p.product_type, m.manufacture_name "
        "FROM product p "
        "INNER JOIN manufacture m ON p.id_manufacture = m.id_manufacture"
    )
    data = cur.fetchall()
    cur.close()
    
    return render_template('product.html', products=data)

@app.route("/add_product", methods=['GET', 'POST'])
def add_product():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    db = get_db()
    
    if request.method == 'POST':
        name_product = request.form['name_product']
        description = request.form['description']
        product_type = request.form['product_type']
        id_manufacture = request.form['id_manufacture']
        
        cur = db.cursor()
        cur.execute(
            "INSERT INTO product (id_manufacture, name_product, description, product_type) VALUES (%s, %s, %s, %s)",
            (id_manufacture, name_product, description, product_type)
        )
        db.commit()
        cur.close()
        
        flash('Product added successfully!', 'success')
        return redirect(url_for('product'))
        
    # GET: Populate dropdown from manufacture table
    cur = db.cursor()
    cur.execute("SELECT id_manufacture, manufacture_name FROM manufacture")
    manufactures = cur.fetchall()
    cur.close()
    
    return render_template('add_product.html', manufactures=manufactures)

@app.route("/edit_product/<int:id>", methods=['GET', 'POST'])
def edit_product(id):
    if 'username' not in session:
        return redirect(url_for('login'))
        
    db = get_db()
    
    if request.method == 'POST':
        name_product = request.form['name_product']
        description = request.form['description']
        product_type = request.form['product_type']
        id_manufacture = request.form['id_manufacture']
        
        cur = db.cursor()
        cur.execute(
            "UPDATE product SET id_manufacture=%s, name_product=%s, description=%s, product_type=%s WHERE id_product=%s",
            (id_manufacture, name_product, description, product_type, id)
        )
        db.commit()
        cur.close()
        
        flash('Product updated successfully!', 'success')
        return redirect(url_for('product'))
        
    # GET: fetch product and manufactures list
    cur = db.cursor()
    cur.execute("SELECT id_product, id_manufacture, name_product, description, product_type FROM product WHERE id_product=%s", (id,))
    prod = cur.fetchone()
    
    cur.execute("SELECT id_manufacture, manufacture_name FROM manufacture")
    manufactures = cur.fetchall()
    cur.close()
    
    if not prod:
        flash('Product not found!', 'danger')
        return redirect(url_for('product'))
        
    return render_template('edit_product.html', product=prod, manufactures=manufactures)

@app.route("/delete_product/<int:id>")
def delete_product(id):
    if 'username' not in session:
        return redirect(url_for('login'))
        
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM product WHERE id_product=%s", (id,))
    db.commit()
    cur.close()
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('product'))

if __name__ == '__main__':
    app.run(debug=True)