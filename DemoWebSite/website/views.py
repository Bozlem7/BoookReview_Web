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
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # ✅ Tüm kitapları getir
        cursor. execute("""
            SELECT BookID, BookName, BookAuthor, BookImage, AverageRating, TotalReviews
            FROM Books 
            ORDER BY BookID DESC
        """)
        books = cursor.fetchall()
        
        # ✅ Son yorumları getir (opsiyonel)
        cursor.execute("""
            SELECT TOP 5 
                r.ReviewText,
                r.Rating,
                r.ReviewDate,
                u.UserNickName,
                u.UserName
            FROM Reviews r
            INNER JOIN Users u ON r.UsersID = u.UsersID
            ORDER BY r.ReviewDate DESC
        """)
        recent_reviews_raw = cursor.fetchall()
        
        # Yorumları formatla
        recent_reviews = []
        for rv in recent_reviews_raw: 
            recent_reviews.append({
                'comment': rv[0],
                'rating': rv[1],
                'when': rv[2]. strftime('%d. %m.%Y %H:%M') if rv[2] else '—',
                'user_name': rv[3] if rv[3] else rv[4],
                'user_initial': rv[3][0] if rv[3] else (rv[4][0] if rv[4] else 'A')
            })
        
        return render_template("home.html", user=current_user, books=books, recent_reviews=recent_reviews)
        
    except Exception as e:
        print(f"❌ Home hatası: {e}")
        import traceback
        traceback.print_exc()
        flash("Sayfa yüklenirken hata oluştu.", category="error")
        return render_template("home.html", user=current_user, books=[], recent_reviews=[])
    finally:
        try:
            if conn:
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
            try:
                conn = open_connection()
                cursor = conn.cursor()
                
                # Kullanıcının ID'sini al
                user_id = int(current_user.id)
                
                # ✅ STORED PROCEDURE ile yorum ekle
                cursor.execute(
                    "EXEC usp_AddBookReview ?, ?, ?, ? ",
                    (book_id, user_id, review_text. strip(), float(rating))
                )
                
                conn.commit()
                flash("Yorumunuz başarıyla eklendi!", category="success")
                return redirect(url_for('views.book_details', book_id=book_id))
                
            except Exception as e:  
                print(f"❌ Yorum ekleme hatası: {e}")
                flash("Yorum eklenirken hata oluştu.", category="error")
            finally:
                try:
                    if conn:
                        conn.close()
                except:
                    pass
    
    # GET request - Kitap detaylarını göster
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # ✅ VIEW'den kitap bilgilerini getir
        cursor.execute(
            "SELECT BookID, BookName, BookAuthor, BookSummary, BookImage, BookPublishDate, AverageRating, TotalReviews FROM vw_BookDetails WHERE BookID = ?",
            (book_id,)
        )
        book = cursor.fetchone()
        
        if not book:
            flash("Kitap bulunamadı.", category="error")
            return redirect(url_for('views.home'))
        
        # ✅ VIEW'den yorumları getir
        cursor.execute(
            "SELECT ReviewID, ReviewText, Rating, ReviewDate, UserNickName, UserName, UserSurname FROM vw_BookReviews WHERE BookID = ?  ORDER BY ReviewDate DESC",
            (book_id,)
        )
        reviews = cursor.fetchall()
        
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
        return redirect(url_for('views. home'))
    finally:
        try:
            if conn:
                conn.close()
        except:
            pass

