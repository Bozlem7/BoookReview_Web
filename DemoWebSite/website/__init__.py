# -*- coding: utf-8 -*-
#uygulama yapılandırmasını başlatır python ile çalıştığını vurgular
#uygulama için gerekli olan tüm ayarlar burada düzenlenir 
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from os import path
from .database import open_connection
from types import SimpleNamespace

db = SQLAlchemy()
DB_NAME = "database.db"

##uygulama başlatma fonksiyonu
def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'süpergizlisifre'
    #flaksın güvenlik anahtarıdır 
    #oturum açma işlemleri ve onları şifrelemek için kullanılır
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_NAME}'
    
    # ✅ Türkçe karakter desteği için Flask encoding ayarı
    app.config['JSON_AS_ASCII'] = False
    
    db.init_app(app)
    
    # Response charset header'ı ekle
    @app.after_request
    def set_charset(response):
        if 'Content-Type' in response.headers:
            response.headers['Content-Type'] = response.headers['Content-Type'].replace('charset=ISO-8859-1', 'charset=UTF-8')
            if 'charset' not in response.headers['Content-Type']:
                response.headers['Content-Type'] += '; charset=UTF-8'
        return response   



    from .views import views
    from .auth import auth
    from .database import open_connection

    app.register_blueprint(views, url_prefix='/')
    app.register_blueprint(auth, url_prefix='/')

    from  .models import User, Note
    create_database(app)
    
    # BookReadCount senkronizasyonu - App başladığında bir kere çalışır
    _sync_book_read_count()

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        # user_id string olarak gelir; DB'nizdeki PK tipine göre gerekirse cast yapın
        try:
            conn = open_connection()
            cursor = conn.cursor()
            # Sadece ihtiyacımız olan sütunları alıyoruz (UsersID ve UserMail)
            cursor.execute("SELECT UsersID, UserMail FROM Users WHERE UsersID = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                return None
            uid, email = row[0], row[1]
            #basit bir nesne oluşturuyoruz sınf tanımlıyoruz
            user = SimpleNamespace(id=str(uid), email=email)
            #flask-loginin beklediği metodları ekliyoruz
            user.get_id = lambda: str(uid)
            user.is_authenticated = True
            user.is_active = True
            user.is_anonymous = False
            return user
        except Exception as e:
            print("load_user hata:", e)
            return None
        finally:
            #cursor ve bağlantıyı kapatıyoruz
            #cursor için kapatma işlemi
            try:
                if cursor is not None:
                    try:
                        cursor.close()
                    except Exception:
                        pass
            except Exception:
                pass
            #conn için kapatma işlemi
            try:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
            except Exception:
                pass
    return app 

def create_database(app):
    if not path.exists('website/' + DB_NAME):
        with app.app_context(): db.create_all()
        print('Veritabanı oluşturuldu!')

def _sync_book_read_count():
    """App başladığında BookReadCount senkronizasyonu yap."""
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # 1. Tüm kullanıcılar için okunan kitap sayısını hesapla ve güncelle
        cursor.execute("""
            UPDATE dbo.Users
            SET BookReadCount = (
                SELECT COUNT(DISTINCT BookID)
                FROM dbo.UsersBook
                WHERE UsersID = dbo.Users.UsersID 
                  AND ReadStatus IN ('okundu', 'Okundu', 'okudu', 'Okudu')
            )
            WHERE UsersID IN (SELECT DISTINCT UsersID FROM dbo.UsersBook)
        """)
        
        # 2. NULL veya negatif değerleri 0 yap
        cursor.execute("""
            UPDATE dbo.Users
            SET BookReadCount = 0
            WHERE BookReadCount IS NULL OR BookReadCount < 0
        """)
        
        conn.commit()
        print("[INFO] BookReadCount senkronizasyonu tamamlandı.")
        
    except Exception as e:
        print(f"[WARNING] BookReadCount senkronizasyonu hatası: {e}")
    finally:
        try:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
        except:
            pass
