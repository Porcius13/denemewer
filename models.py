import sqlite3
import uuid
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

def init_db():
    """Veritabanını başlat"""
    conn = sqlite3.connect('favit.db')
    cursor = conn.cursor()
    
    # Kullanıcılar tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            profile_url TEXT UNIQUE
        )
    ''')
    
    # Ürünler tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            name TEXT NOT NULL,
            price TEXT NOT NULL,
            image TEXT,
            brand TEXT NOT NULL,
            url TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Koleksiyonlar tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS collections (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            type TEXT NOT NULL,
            is_public BOOLEAN DEFAULT 1,
            share_url TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Koleksiyon ürünleri tablosu
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS collection_products (
            id TEXT PRIMARY KEY,
            collection_id TEXT NOT NULL,
            product_id TEXT NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (collection_id) REFERENCES collections (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    conn.commit()
    conn.close()

class User(UserMixin):
    def __init__(self, id, username, email, password_hash, created_at, profile_url):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.created_at = created_at
        self.profile_url = profile_url
    
    @staticmethod
    def get_by_id(user_id):
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data:
            return User(*user_data)
        return None
    
    @staticmethod
    def get_by_username(username):
        """Kullanıcı adına göre kullanıcı getir"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data:
            return User(*user_data)
        return None
    
    @staticmethod
    def get_by_email(email):
        """Email'e göre kullanıcı getir"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data:
            return User(*user_data)
        return None
    
    @staticmethod
    def get_by_profile_url(profile_url):
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE profile_url = ?', (profile_url,))
        user_data = cursor.fetchone()
        conn.close()
        
        if user_data:
            return User(*user_data)
        return None
    
    @staticmethod
    def create(username, email, password):
        """Yeni kullanıcı oluştur"""
        user_id = str(uuid.uuid4())
        profile_url = f"user_{user_id[:8]}"
        password_hash = generate_password_hash(password)
        
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO users (id, username, email, password_hash, profile_url)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, username, email, password_hash, profile_url))
        
        conn.commit()
        conn.close()
        
        return User(user_id, username, email, password_hash, datetime.now(), profile_url)
    
    def check_password(self, password):
        """Şifre kontrolü"""
        return check_password_hash(self.password_hash, password)
    
    def get_products(self):
        """Kullanıcının ürünlerini getir"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM products WHERE user_id = ? ORDER BY created_at DESC', (self.id,))
        products = cursor.fetchall()
        conn.close()
        
        return [Product(*product) for product in products]
    
    def get_collections(self):
        """Kullanıcının koleksiyonlarını getir"""
        return Collection.get_user_collections(self.id)

class Product:
    def __init__(self, id, user_id, name, price, image, brand, url, created_at):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.price = price
        self.image = image
        self.brand = brand
        self.url = url
        self.created_at = created_at
    
    @staticmethod
    def create(user_id, name, price, image, brand, url):
        """Yeni ürün oluştur"""
        product_id = str(uuid.uuid4())
        
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO products (id, user_id, name, price, image, brand, url)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (product_id, user_id, name, price, image, brand, url))
        
        conn.commit()
        conn.close()
        
        return Product(product_id, user_id, name, price, image, brand, url, datetime.now())
    
    @staticmethod
    def delete(product_id, user_id):
        """Ürün sil"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('DELETE FROM products WHERE id = ? AND user_id = ?', (product_id, user_id))
        conn.commit()
        conn.close()

class Collection:
    def __init__(self, id, user_id, name, description, type, is_public, share_url, created_at):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.description = description
        self.type = type
        self.is_public = is_public
        self.share_url = share_url
        self.created_at = created_at
    
    @staticmethod
    def create(user_id, name, description, type, is_public=True):
        """Yeni koleksiyon oluştur"""
        collection_id = str(uuid.uuid4())
        share_url = f"collection_{collection_id[:8]}"
        
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO collections (id, user_id, name, description, type, is_public, share_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (collection_id, user_id, name, description, type, is_public, share_url, datetime.now()))
        
        conn.commit()
        conn.close()
        
        return Collection(collection_id, user_id, name, description, type, is_public, share_url, datetime.now())
    
    @staticmethod
    def get_by_id(collection_id):
        """ID ile koleksiyon getir"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM collections WHERE id = ?', (collection_id,))
        collection_data = cursor.fetchone()
        conn.close()
        
        if collection_data:
            return Collection(*collection_data)
        return None
    
    @staticmethod
    def get_by_share_url(share_url):
        """Share URL ile koleksiyon getir"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM collections WHERE share_url = ?', (share_url,))
        collection_data = cursor.fetchone()
        conn.close()
        
        if collection_data:
            return Collection(*collection_data)
        return None
    
    @staticmethod
    def get_user_collections(user_id):
        """Kullanıcının koleksiyonlarını getir"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM collections WHERE user_id = ? ORDER BY created_at DESC', (user_id,))
        collections = cursor.fetchall()
        conn.close()
        
        return [Collection(*collection) for collection in collections]
    
    def get_products(self):
        """Koleksiyondaki ürünleri getir"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT p.* FROM products p
            JOIN collection_products cp ON p.id = cp.product_id
            WHERE cp.collection_id = ?
            ORDER BY cp.added_at DESC
        ''', (self.id,))
        products = cursor.fetchall()
        conn.close()
        
        return [Product(*product) for product in products]
    
    def add_product(self, product_id):
        """Koleksiyona ürün ekle"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        
        # Ürünün zaten koleksiyonda olup olmadığını kontrol et
        cursor.execute('SELECT id FROM collection_products WHERE collection_id = ? AND product_id = ?', (self.id, product_id))
        if cursor.fetchone():
            conn.close()
            return False
        
        cp_id = str(uuid.uuid4())
        cursor.execute('''
            INSERT INTO collection_products (id, collection_id, product_id)
            VALUES (?, ?, ?)
        ''', (cp_id, self.id, product_id))
        
        conn.commit()
        conn.close()
        return True
    
    def remove_product(self, product_id):
        """Koleksiyondan ürün çıkar"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('DELETE FROM collection_products WHERE collection_id = ? AND product_id = ?', (self.id, product_id))
        conn.commit()
        conn.close()
    
    def delete(self):
        """Koleksiyonu sil"""
        conn = sqlite3.connect('favit.db')
        cursor = conn.cursor()
        cursor.execute('DELETE FROM collection_products WHERE collection_id = ?', (self.id,))
        cursor.execute('DELETE FROM collections WHERE id = ?', (self.id,))
        conn.commit()
        conn.close() 