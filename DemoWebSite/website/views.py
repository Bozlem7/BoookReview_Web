# -*- coding: utf-8 -*-
from flask import Blueprint, flash,render_template,request,jsonify, url_for,current_app,redirect
from flask_login import login_user, login_required, logout_user, current_user
from .models import Note    
from . import db
import json, os,re
from .database import open_connection


views = Blueprint('views', __name__) 

def _normalize_name(s):
    # küçük harfe çevir, baş/son boşlukları sil, çoklu boşlukları tek boşluğa indir
    if not s:
        return ''
    s = s.strip().lower()
    s = re.sub(r'\s+', ' ', s)
    return s

def _find_actual_filename(basename, folder):
    """
    Klasörde basename'e "esnek" eşleşen gerçek filename'i bulmaya çalışır.
    Eşleme: küçük harf, boşlukları yok sayma ve '.' öncesi fazladan boşluğu dikkate alma.
    """
    if not basename:
        return None
    target = _normalize_name(basename)
    # normalize '.' öncesi boşlukları da temizle
    target = re.sub(r'\s+\.', '.', target)

    try:
        files = os.listdir(folder)
    except Exception:
        return None

    for f in files:
        # dosya değilse skip
        full = os.path.join(folder, f)
        if not os.path.isfile(full):
            continue
        fname_norm = _normalize_name(f)
        fname_norm = re.sub(r'\s+\.', '.', fname_norm)

        # tam eşleşme
        if fname_norm == target:
            return f
        # boşlukları tamamen kaldırıp karşılaştırma (tolerant)
        if re.sub(r'\s+', '', fname_norm) == re.sub(r'\s+', '', target):
            return f
    return None

@views.route('/')
@views.route('/home')
@login_required
def home():
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # Kitap + yazar + ortalama puan
        cursor.execute("""
            SELECT
                BookID,
                BookName,
                BookAuthor,
                BookImagePath,
                AverageScore,
                CommentCount
            FROM dbo.vw_AllBooks
            ORDER BY BookID DESC
        """)
        rows = cursor.fetchall()
        books = []
        for r in rows:
            # Resim yolunu tamamla
            image_path = r.BookImagePath
            if image_path:
                image_path = os.path.basename(image_path)        # sadece dosya adını al
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"
            
            books.append({
                'BookID': r.BookID,
                'BookName': r.BookName,
                'BookAuthor': r.BookAuthor,
                'BookImagePath': image_path,
                'AverageScore': r.AverageScore,
                'CommentCount': r.CommentCount,
            })

        return render_template(
            "home.html",
            user=current_user,
            books=books
        )
        
    except Exception as e:
        import traceback
        print("❌ Home hatası:", e)
        traceback.print_exc()
        flash("Sayfa yüklenirken hata oluştu.", category="error")
        return render_template("home.html", user=current_user, books=[])
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/delete-note', methods=['POST'])
def delete_note():  
    note = json.loads(request.data) # this function expects a JSON from the INDEX.js file 
    noteId = note['noteId']
    note = Note.query.get(noteId)
    if note:
        if note.user_id == current_user.id:
            db.session.delete(note)
            db.session.commit()

    return jsonify({})

# =============================================
# BOOK DETAILS PAGE - YENİ FONKSİYON EKLE
# =============================================
@views.route('/book/<int:book_id>', methods=['GET', 'POST'])
@login_required
def book_details(book_id):
    if request.method == 'POST':  
        # Yorum ekleme işlemi
        review_text = request.form.get('reviewText')
        rating = request.form.get('rating')
        
        if not review_text or len(review_text.strip()) < 10:
            flash("Yorum en az 10 karakter olmalıdır.", category="error")
        elif not rating:
            flash("Lütfen puan seçiniz.", category="error")
        else:
            conn = None
            try:
                conn = open_connection()
                cursor = conn.cursor()
                
                # Kullanıcının ID'sini al
                user_id = int(current_user.id)
                
                # ✅ STORED PROCEDURE ile yorum ekle
                cursor.execute(
                    "EXEC usp_AddBookReview ?, ?, ?, ? ",
                    (book_id, user_id, review_text.strip(), float(rating))
                )
                
                conn.commit()
                flash("Yorumunuz başarıyla eklendi!", category="success")
                return redirect(url_for('views.book_details', book_id=book_id))
                
            except Exception as e:  
                print(f"❌ Yorum ekleme hatası: {e}")
                flash("Yorum eklenirken hata oluştu.", category="error")
            finally:
                if conn:
                    try:
                        conn.close()
                    except:
                        pass
    
    # GET request - Kitap detaylarını göster
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # ✅ VIEW'den kitap bilgilerini getir (alias ile şablon adlarına eş)
        cursor.execute(
            "SELECT BookID, BookName, BookAuthor, BookImagePath, BookPublishDate AS PublishDate, ISBN_No, AverageRating AS AverageScore FROM vw_BookDetails WHERE BookID = ?",
            (book_id,)
        )
        row = cursor.fetchone()
        book = None
        if row:
            # Resim yolunu tamamla
            image_path = row.BookImagePath
            if image_path:
                image_path = os.path.basename(image_path)
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"
            
            book = {
                'BookID': row.BookID,
                'BookName': row.BookName,
                'BookAuthor': row.BookAuthor,
                'BookImagePath': image_path,
                'PublishDate': row.PublishDate,
                'ISBN_No': row.ISBN_No,
                'AverageScore': row.AverageScore,
            }
        
        if not book:
            flash("Kitap bulunamadı.", category="error")
            return redirect(url_for('views.home'))
        
        # ✅ VIEW'den yorumları getir
        cursor.execute(
            "SELECT ReviewID, ReviewText, ReviewDate, UserNickName, UserName, UserSurname FROM vw_BookReviews WHERE BookID = ?  ORDER BY ReviewDate DESC",
            (book_id,)
        )
        reviews_rows = cursor.fetchall()
        reviews = []
        for r in reviews_rows:
            reviews.append({
                'ReviewID': r.ReviewID,
                'ReviewText': r.ReviewText,
                'ReviewDate': r.ReviewDate,
                'UserNickName': r.UserNickName,
                'UserName': r.UserName,
                'UserSurname': r.UserSurname,
            })
        
        return render_template(
            "book_details.html", 
            user=current_user, 
            book=book,
            reviews=reviews
        )
        
    except Exception as e:
        print(f"❌ Kitap detay hatası: {e}")
        import traceback
        traceback.print_exc()
        flash("Kitap detayları yüklenirken hata oluştu.", category="error")
        return redirect(url_for('views.home'))
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
