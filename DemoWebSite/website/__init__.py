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
    db.init_app(app)   



    from .views import views
    from .auth import auth
    from .database import open_connection

    app.register_blueprint(views, url_prefix='/')
    app.register_blueprint(auth, url_prefix='/')

    from  .models import User, Note
    create_database(app)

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
