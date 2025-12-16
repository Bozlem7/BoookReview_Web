from flask import Blueprint, flash,render_template,request,jsonify, url_for,current_app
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

@views.route('/', methods=['GET', 'POST'])
@login_required
def home():
    books = []
    try:
        conn = open_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT BookID, BookName, BookImagePath, AverageScore FROM Book ORDER BY BookID DESC")
        rows = cursor.fetchall()

        # physical folder of static images/books
        static_books_dir = os.path.join(current_app.root_path, 'static', 'images', 'books')

        for r in rows:
            book_id = r[0]
            book_name = (r[1] or '').strip() if len(r) > 1 else ''
            raw_img = (r[2] or '').strip() if len(r) > 2 else ''
            avg = r[3] if len(r) > 3 else None

            # normalize: eğer DB'de tam path veya ters slash varsa basename al
            # örn: "C:\... \images\books\abc.jpg" veya "images/books/abc.jpg" veya "abc.jpg"
            basename = os.path.basename(raw_img.replace('\\', '/'))

            actual_fname = _find_actual_filename(basename, static_books_dir)
            if actual_fname:
                file_on_disk = os.path.join(static_books_dir, actual_fname)
                # cache-bust için modification time parametresi ekliyoruz
                try:
                    mtime = int(os.path.getmtime(file_on_disk))
                except Exception:
                    mtime = None
                if mtime:
                    cover_url = url_for('static', filename='images/books/' + actual_fname, v=mtime)
                else:
                    cover_url = url_for('static', filename='images/books/' + actual_fname)
            else:
                # fallback placeholder
                cover_url = url_for('static', filename='images/books/cover-placeholder.png')

            books.append({
                'id': book_id,
                'title': book_name,
                'author': '',  # eğer DB'de yazar sütunu varsa burayı doldur (ör. r[?])
                'cover_url': cover_url,
                'avg_rating': float(avg) if avg is not None else None
            })

    except Exception:
        current_app.logger.exception("Book çekme hatası")
    finally:
        try:
            conn.close()
        except:
            pass

    return render_template('home.html', user=current_user, books=books)

@views.route('/book/<int:book_id>')
def book_detail(book_id):
    """
    Kitap detay sayfası: BookID ile kitabı DB'den çeker ve template'e verir.
    """
    book = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT BookID, BookName, BookImagePath, BackCoverTXT, PublicationYear, ISBN_No, AverageScore "
            "FROM Book WHERE BookID = ?", (book_id,)
        )
        row = cursor.fetchone()
        if row:
            imgname = row[2]  # BookImagePath
            if imgname:
                image_url = url_for('static', filename='images/books/' + imgname)
            else:
                image_url = url_for('static', filename='images/books/cover-placeholder.png')

            book = {
                'id': row[0],         # BookID
                'title': row[1],      # BookName
                'image_url': image_url,
                'description': row[3],# BackCoverTXT
                'year': row[4],       # PublicationYear
                'isbn': row[5],       # ISBN_No
                'avg_score': float(row[6]) if row[6] is not None else None
            }
    except Exception:
        current_app.logger.exception("Book detail çekme hatası")
    finally:
        try:
            conn.close()
        except:
            pass

    if not book:
        return render_template('404.html'), 404

    return render_template('book_detail.html', book=book)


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

