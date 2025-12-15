from hashlib import sha256
from flask import Blueprint, render_template, request, flash, redirect, url_for
#FLASH yanlış yazılan karakter vs olduğunda bilgi gibi yazı yazar
from .models import User
from werkzeug.security import generate_password_hash, check_password_hash
from .import db
#şifreleme için kullanılır şifreyi güvenli hale getirmek için
from flask_login import login_user, login_required, logout_user, current_user
from .database import open_connection
from types import SimpleNamespace
from werkzeug.security import generate_password_hash


auth = Blueprint('auth', __name__) 

#login ekranı tanımlayacağız ama auth.route ile değil başlangıçta tanımlanacak ve giriş yapıldıktan 
# sonra çıkış yapana kadar aynı bilgiler ekranda yer almış olacak 
#o bilgiler üzerinden işlem yapılacak
@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        try:
            conn = open_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT UsersID, UserMail, PasswordHash FROM Users WHERE UserMail = ?", (email, password))
            row = cursor.fetchone()
        except Exception as e:
            print("Database bağlanma hatası:", e)
            row = None
        finally:
            try:
                conn.close()
            except:
                pass
        if not row:
            flash("Email bulunamadı, tekrar deneyin. ", category="error")
            return render_template("login.html", user=current_user)
        uid, user_email, password_hash = row[0], row[1], row[2]

        if check_password_hash(password_hash, password):
            #basit bir kullanıcı nesnesi oluşturuyoruz
            user = SimpleNamespace(id=str(uid), email=user_email)
            user.get_id = lambda: str(uid)
            user.is_authenticated = True
            user.is_active = True
            user.is_anonymous = False

            login_user(user, remember=True)
            flash("Giriş başarılı! ", category="success")
            return redirect(url_for("views.home"))
        else:
            flash("Yanlış parola, tekrar deneyin. ", category="error")
            return render_template("login.html", user=current_user)
    return render_template("login.html", user=current_user)

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

@auth.route('/sign-up', methods=['GET', 'POST'])
def sign_up():
    conn = None
    if request.method == 'POST':
        try:
            email = request.form.get('email')
            first_name = request.form.get('firstName')
            surname = request.form.get('surname')
            nickname = request.form.get('nickname')
            password1= request.form.get('password1')
            password2= request.form.get('password2')
            
            

            if len(email) < 4:
                flash("email 4 karakterden fazla olmalı ", category="error")
                return render_template("sign_up.html", user=current_user)
            elif len(first_name) < 2:
                flash("first name 2 karakterden fazla olmalı ", category="error")
                return render_template("sign_up.html", user=current_user)
            elif password1 != password2:
                flash("passwordler eşleşmiyor ", category="error")
                return render_template("sign_up.html", user=current_user)
            elif len(password1) < 7:
                flash("password 7 karakterden fazla olmalı ", category="error")
                return render_template("sign_up.html", user=current_user)

            conn = open_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT UsersID, UserMail, UserNickName FROM Users WHERE UserMail = ? OR UserNickName = ?",
            (email, nickname))

            existing_user = cursor.fetchone()
            #veritabanında böyle bir kullanıcı var mı kontrolü sağlanır
            if existing_user:
                existing_email = existing_user[1]
                existing_nickname = existing_user[2]
                if existing_email == email and existing_nickname == nickname:
                    flash("Email ve nickname zaten kullanılıyor. ", category="error")
                elif existing_email == email:
                    flash("Email zaten kullanılıyor. ", category="error")
                elif existing_nickname == nickname:
                    flash("Nickname zaten kullanılıyor. ", category="error")
                return render_template("sign_up.html", user=current_user)
                
            password = generate_password_hash(password1, method= "pbkdf2:sha256")
            
            cursor.execute(
                "INSERT INTO Users (UserMail, UserName, UserSurname, UserNickName, PasswordHash) VALUES (?, ?, ?, ?, ?)",
                (email, first_name, surname, nickname, password))
            conn.commit()
            flash("Hesap oluşturuldu! Giriş yapabilirsiniz. ", category="success")
            return redirect(url_for("views.home"))
        
        except Exception as e:
            import traceback
            import logging
            logging.exception("Kayıt hatası:")
            traceback.print_exc()
            
            print("Kayıt hatası:", e)
            flash("Kayıt sırasında bir hata oluştu.", category="error")
            return render_template("sign_up.html", user=current_user)
        finally:
            try:
                if conn:
                    conn.close()
            except Exception:
                pass

    return render_template("sign_up.html", user=current_user)
