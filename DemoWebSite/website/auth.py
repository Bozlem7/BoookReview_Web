from hashlib import sha256
from flask import Blueprint, render_template, request, flash, redirect, url_for
#FLASH yanlış yazılan karakter vs olduğunda bilgi gibi yazı yazar
from .models import User
from werkzeug.security import generate_password_hash, check_password_hash
from .import db
#şifreleme için kullanılır şifreyi güvenli hale getirmek için
from flask_login import login_user, login_required, logout_user, current_user
from .database import open_connection


auth = Blueprint('auth', __name__) 

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()
        if user:
            if check_password_hash(user.password, password):
                login_user(user, remember=True)
                flash("Giriş başarılı! ", category="success")
                #ana sayfaya yönlendirme kodu eklenmeli
                return redirect(url_for("views.home"))
            else:
                flash("Yanlış parola, tekrar deneyin. ", category="error")
        else:
            flash("Email bulunamadı, tekrar deneyin. ", category="error")
    return render_template("login.html", user=current_user)

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

@auth.route('/sign-up', methods=['GET', 'POST'])
def sign_up():
    if request.method == 'POST':
        email = request.form.get('email')
        first_name = request.form.get('firstName')
        surname = request.form.get('surname')
        nickname = request.form.get('nickname')
        password1= request.form.get('password1')
        password2= request.form.get('password2')
    
        # Not: Email kontrolü için SQL Server'dan sorgu yapılması gerekir
        # Şu an SQLAlchemy User modeli kullanıldığı için SQLite veritabanını kontrol eder
        # user = User.query.filter_by(email=email).first()
        # if user:
        #     flash("Email zaten kullanılıyor. ", category="error")
        if len(email) < 4:
            flash("email 4 karakterden fazla olmalı ", category="error")
        elif len(first_name) < 2:
            flash("first name 2 karakterden fazla olmalı ", category="error")
        elif password1 != password2:
            flash("passwordler eşleşmiyor ", category="error")
        elif len(password1) < 7:
            flash("password 7 karakterden fazla olmalı ", category="error")
        else:
            # SQL Server veritabanına bağlan (sadece POST isteğinde)
            try:
                conn = open_connection()
                cursor = conn.cursor()
                
                password = generate_password_hash(password1, method= "pbkdf2:sha256")
                #sha256 şifreleme metodu kullanarak hashing işlemi yapıldı
                cursor.execute("INSERT INTO Users (UserName, UserSurname, UserMail, UserNickName, PasswordHash) VALUES (?, ?, ?, ?, ?)", 
                              (first_name, surname, email, nickname, password))
                conn.commit()
                conn.close()
                
                flash("Hesap oluşturuldu! ", category="success")
                #ana sayfaya yönlendirme kodu eklenmeli  kayıttan sonra direkt ana sayfaya gitsin
                #redirect yönledirme yapar
                return redirect(url_for("views.home"))
            except Exception as e:
                flash(f"Veritabanı hatası: {str(e)}", category="error")
                print(f"Database error: {e}")
    return render_template("sign_up.html", user=current_user)