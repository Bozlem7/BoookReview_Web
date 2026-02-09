# -*- coding: utf-8 -*-
from flask import Blueprint, flash,render_template,request,jsonify, url_for,current_app,redirect
from flask_login import login_user, login_required, logout_user, current_user
from .models import Note    
from . import db
import json, os, re, traceback
from .database import open_connection
from datetime import datetime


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
        
        # EN BEĞENİLEN KİTAPLAR (AverageScore >= 7, NULL OLMAYANLAR)
        cursor.execute("""
            SELECT
                BookID,
                BookName,
                BookAuthor,
                BookImagePath,
                AverageScore,
                CommentCount
            FROM dbo.vw_AllBooks
            WHERE AverageScore >= 7
            ORDER BY AverageScore DESC, BookID DESC
        """)
        try:
            popular_rows = cursor.fetchall()
        except UnicodeDecodeError:
            # Bozuk karakterlerde fallback
            popular_rows = []
            
        popular_books = []
        for r in popular_rows:
            try:
                image_path = r.BookImagePath
                if image_path:
                    image_path = os.path.basename(image_path)
                    if not image_path.startswith(('http://', 'https://', '/')):
                        image_path = f"/static/images/books/{image_path}"
                
                book_name = r.BookName
                if isinstance(book_name, bytes):
                    book_name = book_name.decode('utf-8', errors='ignore')
                
                popular_books.append({
                    'BookID': r.BookID,
                    'BookName': book_name,
                    'BookAuthor': r.BookAuthor,
                    'BookImagePath': image_path,
                    'AverageScore': r.AverageScore,
                    'CommentCount': r.CommentCount,  # Trigger tarafından güncellenmiş değer
                })
            except Exception as item_err:
                print(f"[WARN] Row decode error: {item_err}")
                continue
        
        # TÜM KİTAPLAR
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
        try:
            all_rows = cursor.fetchall()
        except UnicodeDecodeError:
            all_rows = []
            
        all_books = []
        for r in all_rows:
            try:
                image_path = r.BookImagePath
                if image_path:
                    image_path = os.path.basename(image_path)
                    if not image_path.startswith(('http://', 'https://', '/')):
                        image_path = f"/static/images/books/{image_path}"
                
                all_books.append({
                    'BookID': r.BookID,
                    'BookName': r.BookName,
                    'BookAuthor': r.BookAuthor,
                    'BookImagePath': image_path,
                    'AverageScore': r.AverageScore,
                    'CommentCount': r.CommentCount,
                })
            except Exception as item_err:
                print(f"[WARN] Row decode error: {item_err}")
                continue

        return render_template(
            "home.html",
            user=current_user,
            popular_books=popular_books,
            all_books=all_books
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


@views.route('/complete-book', methods=['GET', 'POST'])
@login_required
def complete_book():
    """Book completion form: select book, provide mandatory rating and optional comment.

    POST behavior (no stored procedures):
      - If user has UsersBook with ReadStatus='okunacak' -> UPDATE ReadStatus='okundu', set Score, ReviewText, ReadingFinishDate = now; preserve ReadingStartDate if present.
      - If user has UsersBook with ReadStatus='okudu' or 'okundu' -> do not change; inform user that confirmation will be requested (no change now).
      - If no UsersBook row exists -> INSERT new row with ReadStatus='okundu', Score, ReviewText, ReadingFinishDate = now, ReadingStartDate left NULL.

    Note: Does not create triggers/stored-procedures; keeps logic simple and extensible.
    """
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()

        user_id = int(current_user.id)

        # Fetch all books for dropdown
        cursor.execute("""
            SELECT BookID, BookName, BookAuthor
            FROM dbo.vw_AllBooks
            ORDER BY BookName
        """)
        rows = cursor.fetchall()
        books = []
        for r in rows:
            books.append({'BookID': getattr(r, 'BookID', None), 'BookName': getattr(r, 'BookName', None), 'BookAuthor': getattr(r, 'BookAuthor', None)})

        user_id = int(current_user.id)

        if request.method == 'GET':
            # allow preselecting a book via query string e.g. /complete-book?book_id=123
            preselect = None
            try:
                pre_id = request.args.get('book_id')
                if pre_id:
                    try:
                        pid = int(pre_id)
                    except Exception:
                        pid = None
                    if pid:
                        # find title for UX preview
                        title = None
                        for b in books:
                            if b.get('BookID') == pid:
                                title = b.get('BookName')
                                break
                        preselect = {'book_id': pid, 'title': title}

            except Exception:
                preselect = None

            return render_template('complete_book.html', user=current_user, books=books, preselect=preselect)

        # POST: save
        form = request.form
        book_id = int(form.get('book_id') or 0)
        rating = form.get('rating')
        comment = form.get('comment') or ''
        
        # Türkçe karakterler için encoding düzeltmesi
        if isinstance(comment, str):
            try:
                comment = comment.encode('utf-8').decode('utf-8')
            except:
                pass

        # Validation
        if not book_id:
            flash('Lütfen bir kitap seçin.', 'error')
            return render_template('complete_book.html', user=current_user, books=books)
        if not rating:
            flash('Değerlendirme (puan) zorunludur.', 'error')
            return render_template('complete_book.html', user=current_user, books=books)

        try:
            rating_val = float(rating)
        except Exception:
            flash('Geçersiz puan değeri.', 'error')
            return render_template('complete_book.html', user=current_user, books=books)

        user_id = int(current_user.id)
        now = datetime.now()

        # Stored procedure çağrısı
        try:
            cursor.execute(
                "EXEC usp_SaveFinishedBook @UsersID = ?, @BookID = ?, @Score = ?, @FinishDate = ?, @Comment = ?",
                (user_id, book_id, rating_val, now, comment if comment.strip() else None)
            )
            conn.commit()
            print(f"[DEBUG] Book marked as read: book_id={book_id}, user_id={user_id}, rating={rating_val}, comment={comment[:50] if comment else 'None'}")
            
        except Exception as exec_err:
            print(f"[ERROR] Procedure execution failed: {exec_err}")
            traceback.print_exc()
            flash('Kaydetme sırasında bir hata oluştu.', 'error')
            return render_template('complete_book.html', user=current_user, books=books)

        flash('Kitap başarıyla okundu olarak kaydedildi.', 'success')
        return redirect(url_for('views.category_read'))

    except Exception as e:
        print('❌ Complete book hatası:', e)
        traceback.print_exc()
        flash('Kaydetme sırasında bir hata oluştu. Lütfen tekrar deneyin.', 'error')
        return render_template('complete_book.html', user=current_user, books=books)
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/start-reading', methods=['GET', 'POST'])
@login_required
def start_reading():
    """Start reading a selected book. Calls stored procedure to upsert UsersBook
    with ReadStatus = 'okuyorum'. The stored procedure encapsulates update/insert logic.
    """
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        user_id = int(current_user.id)

        # Fetch all books for dropdown
        cursor.execute("""
            SELECT BookID, BookName, BookAuthor
            FROM dbo.vw_AllBooks
            ORDER BY BookName
        """)
        rows = cursor.fetchall()
        books = []
        for r in rows:
            books.append({'BookID': getattr(r, 'BookID', None), 'BookName': getattr(r, 'BookName', None), 'BookAuthor': getattr(r, 'BookAuthor', None)})

        if request.method == 'GET':
                # try to fetch current reading books for this user from slim view
                reading_books = []
                try:
                    cursor.execute("SELECT * FROM dbo.vw_UserReadingBooks_Slim WHERE UsersID = ?", (user_id,))
                    rb_rows = cursor.fetchall()
                    try:
                        print(f"[DEBUG] start_reading: vw_UserReadingBooks_Slim returned {len(rb_rows)} rows for UsersID={user_id}")
                        if len(rb_rows) > 0:
                            try:
                                print('[DEBUG] start_reading first row:', rb_rows[0])
                            except Exception:
                                pass
                    except Exception:
                        pass
                    # map slim view columns to simple dicts
                    for r in rb_rows:
                        try:
                            title = getattr(r, 'BookTitle', None) or getattr(r, 'BookName', None)
                        except Exception:
                            title = None
                        try:
                            cover = getattr(r, 'BookCoverImage', None) or getattr(r, 'BookImagePath', None)
                        except Exception:
                            cover = None
                        try:
                            bid = getattr(r, 'BookID', None)
                        except Exception:
                            bid = None
                        try:
                            author_first = getattr(r, 'AuthorFirstName', None)
                            author_last = getattr(r, 'AuthorLastName', None)
                            author = ' '.join(filter(None, [author_first, author_last])).strip() if (author_first or author_last) else None
                        except Exception:
                            author = None

                        if cover:
                            c = os.path.basename(cover)
                            if not c.startswith(('http://','https://','/')):
                                cover = f"/static/images/books/{c}"

                        reading_books.append({'BookID': bid, 'BookTitle': title, 'BookAuthor': author, 'BookCoverImage': cover})
                except Exception:
                    reading_books = []

                return render_template('start_reading.html', user=current_user, books=books, reading_books=reading_books)

        # POST: user submitted a book selection
        form = request.form
        book_id = int(form.get('book_id') or 0)
        if not book_id:
            flash('Lütfen bir kitap seçin.', 'error')
            return render_template('start_reading.html', user=current_user, books=books)
        now = datetime.now()

        # ✅ DOĞRUDAN SQL (prosedür bypass)
        try:
            # Önce mevcut kayıt kontrol et
            cursor.execute(
                "SELECT ReadStatus FROM dbo.UsersBook WHERE UsersID = ? AND BookID = ?",
                (user_id, book_id)
            )
            existing_row = cursor.fetchone()
            
            if existing_row:
                # UPDATE: Mevcut kayıt varsa güncelle
                cursor.execute(
                    """UPDATE dbo.UsersBook 
                    SET ReadStatus = 'okuyorum', StartDateS = ?
                    WHERE UsersID = ? AND BookID = ?""",
                    (now, user_id, book_id)
                )
                success = True
                message = 'Kitap okumaya başlandı!'
                print(f"[DEBUG] Book marked as reading (UPDATE): book_id={book_id}")
            else:
                # INSERT: Yeni kayıt ekle
                cursor.execute(
                    """INSERT INTO dbo.UsersBook (UsersID, BookID, ReadStatus, StartDateS)
                    VALUES (?, ?, 'okuyorum', ?)""",
                    (user_id, book_id, now)
                )
                success = True
                message = 'Kitap okumaya başlandı!'
                print(f"[DEBUG] Book marked as reading (INSERT): book_id={book_id}")
            
            conn.commit()
            print("[DEBUG] Commit başarılı")
            flash(message, 'success')
            return redirect(url_for('views.category_reading'))
                
        except Exception as exec_err:
            print(f"[ERROR] SQL execution failed: {exec_err}")
            import traceback
            traceback.print_exc()
            flash(f'İşlem başarısız: {exec_err}', 'error')
            return render_template('start_reading.html', user=current_user, books=books)

    except Exception as e:
        import traceback
        print('❌ Start reading hatası:', e)
        traceback.print_exc()
        flash('İşlem sırasında bir hata oluştu. Lütfen tekrar deneyin.', 'error')
        return render_template('start_reading.html', user=current_user, books=books if 'books' in locals() else [])
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


# =============================================
# OKUMAKTA OLAN KİTABI LİSTEDEN ÇIKAR
# =============================================
@views.route('/remove-from-reading/<int:book_id>', methods=['POST'])
@login_required
def remove_from_reading(book_id):
    conn = None
    try:
        user_id = int(current_user.id)
        print(f"[DEBUG] Removing book {book_id} from reading for user {user_id}")
        conn = open_connection()
        cursor = conn.cursor()
        
        # Prosedürü çağır
        try:
            print(f"[DEBUG] Executing: EXEC dbo.usp_RemoveFromStartReadingList {user_id}, {book_id}")
            cursor.execute("EXEC dbo.usp_RemoveFromStartReadingList ?, ?", (user_id, book_id))
            result = cursor.fetchone()
            print(f"[DEBUG] Procedure result: {result}")
            
            if result:
                success = getattr(result, 'Success', False)
                message = getattr(result, 'Message', 'İşlem tamamlandı.')
                print(f"[DEBUG] Success: {success}, Message: {message}")
                
                if success:
                    conn.commit()
                    print("[DEBUG] Commit successful")
                    flash(message, 'success')
                else:
                    flash(message, 'warning')
            else:
                flash('Prosedür sonuç döndürmedi.', 'error')
                
        except Exception as e:
            print(f"[ERROR] usp_RemoveFromRStartReadingList failed: {e}")
            import traceback
            traceback.print_exc()
            flash(f'İşlem sırasında hata oluştu: {e}', 'error')
            
    except Exception as e:
        import traceback
        print('❌ Remove from reading hatası:', e)
        traceback.print_exc()
        flash('İşlem sırasında bir hata oluştu.', 'error')
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
    
    return redirect(url_for('views.category_reading'))


# =============================================
# TÜM KİTAPLAR SAYFASI
# =============================================
@views.route('/all-books')
@login_required
def all_books():
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # Tüm kitapları getir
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
            "all_books.html",
            user=current_user,
            books=books
        )
        
    except Exception as e:
        import traceback
        print("❌ All Books hatası:", e)
        traceback.print_exc()
        flash("Sayfa yüklenirken hata oluştu.", category="error")
        return render_template("all_books.html", user=current_user, books=[])
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


# =============================================
# ARAMA
# =============================================
@views.route('/search')
@login_required
def search():
    """Search books by title or author (first/last name) and render results with book cover images.
    
    Filtering criteria:
    - Book title: partial match (LIKE)
    - Author's first name: partial match (LIKE)
    - Author's last name: partial match (LIKE)
    
    Returns: BookID, BookTitle, AuthorFirstName, AuthorLastName, BookImagePath for display.
    """
    query = request.args.get('q', '').strip()

    # Empty query: show empty state
    if not query:
        return render_template('search_results.html', user=current_user, books=[], query=query)

    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()

        search_term = f"%{query}%"
        
        # SQL Query from vw_AllBooks view
        # Searches: BookName, BookAuthor
        cursor.execute(
            """
            SELECT
                BookID,
                BookName,
                BookAuthor,
                BookImagePath,
                AverageScore,
                CommentCount
            FROM dbo.vw_AllBooks
            WHERE BookName LIKE ? 
               OR BookAuthor LIKE ?
            ORDER BY BookName ASC
            """,
            (search_term, search_term)
        )

        rows = cursor.fetchall()
        books = []
        for r in rows:
            image_path = getattr(r, 'BookImagePath', None)
            if image_path:
                image_path = os.path.basename(image_path)
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"

            book_author = getattr(r, 'BookAuthor', None) or 'Bilinmiyor'

            books.append({
                'BookID': getattr(r, 'BookID', None),
                'BookTitle': getattr(r, 'BookName', None),
                'AuthorFirstName': '',
                'AuthorLastName': '',
                'AuthorFullName': book_author,
                'BookImagePath': image_path,
                'AverageScore': getattr(r, 'AverageScore', None),
                'CommentCount': getattr(r, 'CommentCount', None),
            })

        return render_template('search_results.html', user=current_user, books=books, query=query)

    except Exception as e:
        import traceback
        print("❌ Search hatası:", e)
        print("Hata detayı:")
        traceback.print_exc()
        flash("Arama yapılırken hata oluştu.", category="error")
        return render_template('search_results.html', user=current_user, books=[], query=query)
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


# =============================================
# KITAPLIĞIM SAYFASI
# =============================================
@views.route('/my-books')
@login_required
def my_books():
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                BookID,
                BookName,
                BookAuthor,
                BookImagePath,
                AverageScore,
                CommentCount
            FROM dbo.vw_AllBooks
            ORDER BY BookID DESC
            """
        )
        rows = cursor.fetchall()

        books = []
        for r in rows:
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

        # Compute which books the user has marked with different statuses
        read_ids = set()
        reading_ids = set()
        to_read_ids = set()
        book_status = {}  # BookID -> status mapping
        
        try:
            user_id = int(current_user.id)
            
            # Get all user's book statuses
            cursor.execute(
                "SELECT BookID, ReadStatus FROM dbo.UsersBook WHERE UsersID = ?",
                (user_id,)
            )
            status_rows = cursor.fetchall()
            
            for row in status_rows:
                try:
                    bid = getattr(row, 'BookID', None) or row[0]
                    status = getattr(row, 'ReadStatus', None) or row[1]
                    
                    if bid is not None and status:
                        book_status[bid] = status.strip().lower()
                        
                        # Categorize by status
                        if status.strip().lower() in ('okundu', 'okudu'):
                            read_ids.add(bid)
                        elif status.strip().lower() in ('okuyor', 'okuyorum'):
                            reading_ids.add(bid)
                        elif status.strip().lower() == 'okunacak':
                            to_read_ids.add(bid)
                except Exception:
                    pass
                    
        except Exception:
            read_ids = set()
            reading_ids = set()
            to_read_ids = set()
            book_status = {}

        # Favorites: simple threshold (keep read books here too)
        all_favorites = [b for b in books if b.get('AverageScore') and float(b['AverageScore']) >= 8]
        
        # Only keep favorites that are marked as read
        favorites = []
        
        for fav in all_favorites:
            bid = fav.get('BookID')
            status = book_status.get(bid, None)
            fav['Status'] = status
            
            if bid in read_ids:
                favorites.append(fav)

        # Read: books from the all-books list that are in read_ids
        read = [b for b in books if b.get('BookID') in read_ids]

        reading = []
        
        # Reading books: fetch from dbo.vw_UserReadingBooks_Slim view
        try:
            cursor.execute(
                "SELECT * FROM dbo.vw_UserReadingBooks_Slim WHERE UsersID = ? ORDER BY StartDateS DESC",
                (user_id,)
            )
            reading_rows = cursor.fetchall()
        except Exception:
            # Fallback: direkt UsersBook + vw_AllBooks kullan
            try:
                cursor.execute(
                    """
                    SELECT
                        ub.UsersID,
                        ub.BookID,
                        ab.BookName,
                        ab.BookAuthor,
                        ab.BookImagePath,
                        ub.StartDateS,
                        ub.Score
                    FROM dbo.UsersBook ub
                    INNER JOIN dbo.vw_AllBooks ab ON ub.BookID = ab.BookID
                    WHERE ub.UsersID = ? AND (ub.ReadStatus = 'okuyor' OR ub.ReadStatus = 'okuyorum')
                    ORDER BY ub.StartDateS DESC
                    """,
                    (user_id,)
                )
                reading_rows = cursor.fetchall()
            except Exception:
                reading_rows = []
        
        for r in reading_rows:
            # Get column names for flexible access
            image_path = getattr(r, 'BookCoverImage', None) or getattr(r, 'BookImagePath', None)
            if image_path:
                image_path = os.path.basename(image_path)
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"
            
            # Combine author names if available
            author_first = getattr(r, 'AuthorFirstName', None) or ''
            author_last = getattr(r, 'AuthorLastName', None) or ''
            book_author = ' '.join(filter(None, [author_first.strip(), author_last.strip()])).strip() if (author_first or author_last) else None
            
            # If no author from author names, try BookAuthor field
            if not book_author:
                book_author = getattr(r, 'BookAuthor', None)
            
            reading.append({
                'BookID': getattr(r, 'BookID', None),
                'BookName': getattr(r, 'BookTitle', None) or getattr(r, 'BookName', None),
                'BookAuthor': book_author,
                'BookImagePath': image_path,
                'PublishDate': None,
                'PublisherName': None,
                'ReadingStartDate': getattr(r, 'StartDateS', None),
                'UserRating': getattr(r, 'BookRating', None) or getattr(r, 'Score', None),
            })
        
        # To-Read books: fetch from dbo.vw_UserToReadBooks
        to_read = []
        try:
            cursor.execute(
                """
                SELECT 
                    UsersID,
                    BookID,
                    BookName,
                    BookAuthor,
                    BookImagePath,
                    PublicationYear,
                    PublisherName,
                    AverageScore
                FROM dbo.vw_UserToReadBooks
                WHERE UsersID = ?
                ORDER BY BookName
                """,
                (user_id,)
            )
            to_read_rows = cursor.fetchall()
            
            for r in to_read_rows:
                image_path = getattr(r, 'BookImagePath', None)
                if image_path:
                    image_path = os.path.basename(image_path)
                    if not image_path.startswith(('http://', 'https://', '/')):
                        image_path = f"/static/images/books/{image_path}"
                
                to_read.append({
                    'BookID': getattr(r, 'BookID', None),
                    'BookName': getattr(r, 'BookName', None),
                    'BookAuthor': getattr(r, 'BookAuthor', None),
                    'BookImagePath': image_path,
                    'PublicationYear': getattr(r, 'PublicationYear', None),
                    'PublisherName': getattr(r, 'PublisherName', None),
                    'AverageScore': getattr(r, 'AverageScore', None),
                })
        except Exception:
            to_read = []

        return render_template(
            'my_library.html',
            user=current_user,
            favorites=favorites,
            read=read,
            read_ids=list(read_ids),
            reading=reading,
            to_read=to_read
        )
    except Exception as e:
        import traceback
        print("❌ Kitaplığım hatası:", e)
        traceback.print_exc()
        flash("Kütüphane yüklenirken hata oluştu.", category="error")
        return render_template('my_library.html', user=current_user, favorites=[], read=[], read_ids=[], reading=[], to_read=[])
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


# =============================================
# CATEGORY PLACEHOLDER PAGES
# =============================================
@views.route('/my-books/read')
@login_required
def category_read():
    """My Read Books: fetch only books marked as Read for current user.
    
    Displays each book with:
    - Book details (title, author, cover image, rating)
    - Comment information:
      * If comment exists: display comment text, date, and "Commented" label
      * If no comment: display "No comment yet" placeholder
    """
    conn = None
    books = []
    book_read_count = 0
    try:
        conn = open_connection()
        cursor = conn.cursor()

        user_id = int(current_user.id)
        
        # Fetch BookReadCount from Users table
        try:
            cursor.execute("SELECT BookReadCount FROM dbo.Users WHERE UsersID = ?", (user_id,))
            count_row = cursor.fetchone()
            if count_row and count_row[0]:
                book_read_count = count_row[0]
        except Exception as count_err:
            print(f"[DEBUG] BookReadCount query failed: {count_err}")
            book_read_count = 0

        # Query the updated view with comment information
        try:
            cursor.execute(
                """
                SELECT
                    UserID,
                    BookID,
                    BookTitle,
                    AuthorFullName,
                    BookImagePath,
                    BookRaiting,
                    CommentText,
                    CommentDate,
                    HasComment,
                    ReadStatus
                FROM dbo.vw_UserReadBooks_Summary
                WHERE UserID = ?
                ORDER BY BookTitle ASC
                """,
                (user_id,)
            )
            rows = cursor.fetchall()
            try:
                print(f"[DEBUG] category_read: user_id={user_id}, vw rows={len(rows)}")
                if len(rows) > 0:
                    print('[DEBUG] first row - BookTitle:', getattr(rows[0], 'BookTitle', None))
            except Exception:
                pass
        except Exception as view_err:
            # View missing or column error — fallback to manual join
            print(f"[DEBUG] vw_UserReadBooks_Summary query failed: {view_err}, using fallback join")
            try:
                cursor.execute(
                    """
                    SELECT
                        ub.UsersID AS UserID,
                        ub.BookID AS BookID,
                        ab.BookName AS BookTitle,
                        ab.BookAuthor AS AuthorFullName,
                        ab.BookImagePath AS BookImagePath,
                        ub.Score AS BookRaiting,
                        ub.Comment AS CommentText,
                        ub.CommentDate AS CommentDate,
                        CASE WHEN ub.Comment IS NOT NULL AND ub.Comment != '' THEN 1 ELSE 0 END AS HasComment,
                        ub.ReadStatus
                    FROM dbo.UsersBook ub
                    INNER JOIN dbo.vw_AllBooks ab ON ub.BookID = ab.BookID
                    WHERE ub.UsersID = ? AND ub.ReadStatus IN ('okundu', 'Okundu', 'okudu', 'Okudu')
                    ORDER BY ab.BookName ASC
                    """,
                    (user_id,)
                )
                rows = cursor.fetchall()
                try:
                    print(f"[DEBUG] category_read (fallback join): user_id={user_id}, rows={len(rows)}")
                except Exception:
                    pass
            except Exception as fallback_err:
                print(f"[DEBUG] Fallback join also failed: {fallback_err}")
                rows = []

        for r in rows:
            # Normalize image path if present
            image_path = getattr(r, 'BookImagePath', None)
            if image_path:
                image_path = os.path.basename(image_path)
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"
            
            # Extract comment information
            comment_text = getattr(r, 'CommentText', None)
            comment_date = getattr(r, 'CommentDate', None)
            has_comment = getattr(r, 'HasComment', 0)
            
            # Prepare display values
            if has_comment and comment_text:
                review_text = comment_text
                review_date = comment_date
                comment_status = 'Commented'  # Label for UI
                print(f"[DEBUG] Book {getattr(r, 'BookID', None)}: Has comment dated {comment_date}")
            else:
                review_text = None
                review_date = None
                comment_status = 'No comment yet'  # Placeholder for UI
                print(f"[DEBUG] Book {getattr(r, 'BookID', None)}: No comment")
            
            books.append({
                'BookID': getattr(r, 'BookID', None),
                'BookName': getattr(r, 'BookTitle', None),
                'BookAuthor': getattr(r, 'AuthorFullName', None),
                'BookImagePath': image_path,
                'PublishDate': None,
                'PublisherName': None,
                'ReadingStartDate': None,
                'ReadingFinishDate': None,
                'DurationDays': None,
                'UserRating': getattr(r, 'BookRaiting', None),
                'ReviewText': review_text,
                'ReviewDate': review_date,
                'CommentStatus': comment_status,  # "Commented" or "No comment yet"
                'HasComment': has_comment,
            })

        print(f"[DEBUG] Returning {len(books)} read books for user {user_id}")
        return render_template('read.html', user=current_user, books=books, book_read_count=book_read_count)
    except Exception as e:
        import traceback
        print("❌ Okuduklarım hatası:", e)
        traceback.print_exc()
        flash("Okunan kitaplar yüklenirken hata oluştu.", category="error")
        return render_template('read.html', user=current_user, books=[], book_read_count=0)
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/my-books/reading')
@login_required
def category_reading():
    """My Reading Books: fetch only books marked as Reading for current user."""
    conn = None
    books = []
    try:
        conn = open_connection()
        cursor = conn.cursor()

        user_id = int(current_user.id)

        # Prefer a slim view if available: dbo.vw_UserReadingBooks_Slim
        # This view may expose a reduced set of columns (e.g., BookID/BookTitle/AuthorFirstName/AuthorLastName/BookRating/BookCoverImage).
        rows = []
        try:
            cursor.execute(
                "SELECT * FROM dbo.vw_UserReadingBooks_Slim WHERE UsersID = ?",
                (user_id,)
            )
            rows = cursor.fetchall()
            use_slim = True
            try:
                print(f"[DEBUG] vw_UserReadingBooks_Slim returned {len(rows)} rows for UsersID={user_id}")
                if len(rows) > 0:
                    try:
                        print('[DEBUG] first row columns:', cursor.description)
                        print('[DEBUG] first row sample:', rows[0])
                    except Exception:
                        pass
            except Exception:
                pass
        except Exception:
            use_slim = False

        if not use_slim:
            try:
                cursor.execute(
                    """
                    SELECT
                        ub.UsersID,
                        ub.BookID,
                        ab.BookName,
                        ab.BookAuthor,
                        ab.BookImagePath,
                        ab.BookPublishDate AS PublishDate,
                        ab.PublisherName,
                        ub.StartDateS,
                        ub.Score,
                        ub.ReviewText
                    FROM dbo.UsersBook ub
                    INNER JOIN dbo.vw_AllBooks ab ON ub.BookID = ab.BookID
                    WHERE ub.UsersID = ? AND (ub.ReadStatus = 'Okuyor' OR ub.ReadStatus = 'okuyor' OR ub.ReadStatus = 'Okuyor')
                    ORDER BY ub.StartDateS DESC
                    """,
                    (user_id,)
                )
                rows = cursor.fetchall()
            except Exception:
                rows = []

        # Normalize rows (support for both slim view and detailed view)
        colnames = []
        try:
            colnames = [c[0] for c in cursor.description] if cursor.description else []
        except Exception:
            colnames = []

        for r in rows:
            # convert row to dict-like access
            def get_col(name):
                # try attribute access first (pyodbc Row), then dict-like by index/name
                try:
                    return getattr(r, name)
                except Exception:
                    try:
                        return r[name]
                    except Exception:
                        try:
                            idx = colnames.index(name)
                            return r[idx]
                        except Exception:
                            return None

            # Build mapped fields expected by the template
            book_name = get_col('BookName') or get_col('BookTitle')
            # Combine author first/last if provided by slim view
            author_first = get_col('AuthorFirstName') or get_col('AuthorName')
            author_last = get_col('AuthorLastName')
            if not (author_first or author_last):
                book_author = get_col('BookAuthor') or None
            else:
                book_author = ' '.join(filter(None, [author_first, author_last])).strip()

            image_path = get_col('BookCoverImage') or get_col('BookImagePath')
            if image_path:
                image_path = os.path.basename(image_path)
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"

            books.append({
                'BookID': get_col('BookID'),
                'BookName': book_name,
                'BookAuthor': book_author,
                'BookImagePath': image_path,
                'PublishDate': None,
                'PublisherName': None,
                'ReadingStartDate': None,
                'UserRating': get_col('BookRating') or get_col('Score') or get_col('UserRating'),
                'ReviewText': None,
                'Status': 'Okuyor',
            })
            print(f"[DEBUG] Added book: BookID={get_col('BookID')}, BookName={book_name}")

        # If the slim view returned 0 or 1 rows, try the full join fallback to ensure we list all reading books
        try:
            if use_slim and len(books) <= 1:
                print(f"[DEBUG] vw_UserReadingBooks_Slim returned {len(books)} rows; using fallback join to get full list")
                cursor.execute(
                    """
                    SELECT
                        ub.UsersID,
                        ub.BookID,
                        ab.BookName,
                        ab.BookAuthor,
                        ab.BookImagePath,
                        ab.BookPublishDate AS PublishDate,
                        ab.PublisherName,
                        ub.StartDateS,
                        ub.Score,
                        ub.ReviewText
                    FROM dbo.UsersBook ub
                    INNER JOIN dbo.vw_AllBooks ab ON ub.BookID = ab.BookID
                    WHERE ub.UsersID = ? AND (ub.ReadStatus = 'Okuyor' OR ub.ReadStatus = 'okuyor' OR ub.ReadStatus = 'Okuyor')
                    ORDER BY ub.StartDateS DESC
                    """,
                    (user_id,)
                )
                rows = cursor.fetchall()

                # rebuild books from fallback rows
                books = []
                for r in rows:
                    image_path = r.BookImagePath
                    if image_path:
                        image_path = os.path.basename(image_path)
                        if not image_path.startswith(('http://', 'https://', '/')):
                            image_path = f"/static/images/books/{image_path}"

                    books.append({
                        'BookID': getattr(r, 'BookID', None),
                        'BookName': getattr(r, 'BookName', None),
                        'BookAuthor': getattr(r, 'BookAuthor', None),
                        'BookImagePath': image_path,
                        'PublishDate': getattr(r, 'PublishDate', None),
                        'PublisherName': getattr(r, 'PublisherName', None),
                        'ReadingStartDate': getattr(r, 'StartDateS', None),
                        'UserRating': getattr(r, 'Score', None),
                        'ReviewText': getattr(r, 'ReviewText', None),
                        'Status': 'Okuyor',
                    })
        except Exception:
            pass

        print(f"[DEBUG] Rendering reading page with {len(books)} books for UsersID={user_id}")
        return render_template('reading.html', user=current_user, books=books)
    except Exception as e:
        import traceback
        print("❌ Okumakta olduklarım hatası:", e)
        traceback.print_exc()
        flash("Okumakta olan kitaplar yüklenirken hata oluştu.", category="error")
        return render_template('reading.html', user=current_user, books=[])
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/my-books/reading/<int:book_id>/status', methods=['POST'])
@login_required
def update_reading_status(book_id):
    """Update a reading book status to Read or Abandoned.

    Expects JSON body: {"status": "read"|"abandoned"}
    Maps to UsersBook.ReadStatus values: 'Okudu' (read), 'Yarım' (abandoned).
    """
    data = request.get_json(silent=True) or {}
    desired = (data.get('status') or '').strip().lower()

    status_map = {
        'read': 'Okudu',
        'abandoned': 'Yarım',
    }
    if desired not in status_map:
        return jsonify({'success': False, 'message': 'Geçersiz durum.'}), 400

    new_status = status_map[desired]

    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        user_id = int(current_user.id)

        cursor.execute(
            """
            UPDATE dbo.UsersBook
            SET ReadStatus = ?
            WHERE UsersID = ? AND BookID = ?
            """,
            (new_status, user_id, book_id)
        )
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({'success': False, 'message': 'Kayıt bulunamadı.'}), 404

        return jsonify({'success': True, 'newStatus': new_status})
    except Exception as e:
        import traceback
        print("❌ Okuma durumu güncelleme hatası:", e)
        traceback.print_exc()
        return jsonify({'success': False, 'message': 'Güncelleme başarısız.'}), 500
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/my-books/to-read')
@login_required
def category_to_read():
    """To-Read Books: fetch all books marked with ReadStatus='okunacak' for current user."""
    conn = None
    books = []
    try:
        conn = open_connection()
        cursor = conn.cursor()

        user_id = int(current_user.id)

        try:
            cursor.execute(
                """
                SELECT 
                    UsersID,
                    BookID,
                    BookName,
                    BookAuthor,
                    BookImagePath,
                    PublicationYear,
                    PublisherName,
                    AverageScore
                FROM dbo.vw_UserToReadBooks
                WHERE UsersID = ?
                ORDER BY BookName
                """,
                (user_id,)
            )
            rows = cursor.fetchall()
        except Exception:
            rows = []

        for r in rows:
            image_path = getattr(r, 'BookImagePath', None)
            if image_path:
                image_path = os.path.basename(image_path)
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"

            books.append({
                'BookID': getattr(r, 'BookID', None),
                'BookName': getattr(r, 'BookName', None),
                'BookAuthor': getattr(r, 'BookAuthor', None),
                'BookImagePath': image_path,
                'PublicationYear': getattr(r, 'PublicationYear', None),
                'PublisherName': getattr(r, 'PublisherName', None),
                'AverageScore': getattr(r, 'AverageScore', None),
            })

        return render_template('to_read.html', user=current_user, books=books)
    except Exception as e:
        import traceback
        print("❌ Okunacaklar listesi hatası:", e)
        traceback.print_exc()
        flash("Okunacaklar listesi yüklenirken hata oluştu.", category="error")
        return render_template('to_read.html', user=current_user, books=[])
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/my-books/to-read/<int:book_id>/remove', methods=['POST'])
@login_required
def remove_from_to_read(book_id):
    """Remove book from user's To-Read list via stored procedure.
    
    Calls dbo.usp_RemoveFromToReadList(@UsersID, @BookID), which deletes
    from dbo.UsersBook where ReadStatus = 'okunacak'. Returns Success/Message.
    """
    conn = None
    try:
        user_id = int(current_user.id)
        
        conn = open_connection()
        cursor = conn.cursor()
        
        # Execute stored procedure
        try:
            cursor.execute("EXEC dbo.usp_RemoveFromToReadList ?, ?", (user_id, book_id))
        except Exception as exec_err:
            return jsonify({
                'success': False,
                'message': f'Prosedür çalıştırılamadı: {exec_err}'
            }), 200
        
        result = None
        try:
            result = cursor.fetchone()
        except Exception:
            result = None
        
        try:
            conn.commit()
        except Exception:
            pass
        
        success = False
        message = 'İşlem tamamlandı.'
        if result is not None:
            try:
                success_val = getattr(result, 'Success', None)
                message_val = getattr(result, 'Message', None)
                
                success = bool(success_val) if success_val is not None else False
                message = str(message_val) if message_val is not None else message
                
                print(f"✅ RemoveFromToRead: Success={success_val}, Message={message_val}")
            except Exception as parse_err:
                print(f"❌ Sonuç parse hatası: {parse_err}")
                success = False
                message = f'Sonuç parse hatası: {parse_err}'
        else:
            success = True
            message = 'Kitap okunacaklar listesinden kaldırıldı.'
        
        return jsonify({'success': success, 'message': message}), 200
        
    except Exception as e:
        import traceback
        print(f"❌ Okunacaklardan kaldırma hatası: {e}")
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': 'Bir hata oluştu. Lütfen tekrar deneyin.'
        }), 500
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/my-books/favorites')
@login_required
def category_favorites():
    return render_template('favorites.html', user=current_user)


# =============================================
# MY READ BOOKS PAGE (replaces My Library)
# =============================================
@views.route('/my-read-books')
@login_required
def my_read_books():
    """List only books the current user has marked as Read.

    Uses dbo.vw_UserReadBooks_Summary view with columns:
      - UserID, BookID, BookTitle, AuthorFullName, BookRaiting, BookImage, CommentText, CommentDate, HasComment
    
    Displays comment information:
      - If HasComment=1: Show comment text and date with "Commented" label
      - If HasComment=0: Show "No comment yet" placeholder
    """
    conn = None
    books = []
    try:
        conn = open_connection()
        cursor = conn.cursor()

        user_id = int(current_user.id)

        try:
            cursor.execute(
                """
                SELECT 
                    UserID,
                    BookID,
                    BookTitle,
                    AuthorFullName,
                    BookImage,
                    BookRaiting,
                    CommentText,
                    CommentDate,
                    HasComment
                FROM dbo.vw_UserReadBooks_Summary
                WHERE UserID = ?
                ORDER BY BookID DESC
                """,
                (user_id,)
            )
            rows = cursor.fetchall()
        except Exception as view_err:
            print(f"[DEBUG] vw_UserReadBooks_Summary failed: {view_err}, using fallback")
            # Fallback to manual join
            try:
                cursor.execute(
                    """
                    SELECT 
                        ub.UsersID AS UserID,
                        ub.BookID,
                        ab.BookName AS BookTitle,
                        ab.BookAuthor AS AuthorFullName,
                        ab.BookImagePath AS BookImage,
                        ub.Score AS BookRaiting,
                        ub.Comment AS CommentText,
                        ub.CommentDate,
                        CASE WHEN ub.Comment IS NOT NULL AND ub.Comment != '' THEN 1 ELSE 0 END AS HasComment
                    FROM dbo.UsersBook ub
                    INNER JOIN dbo.vw_AllBooks ab ON ub.BookID = ab.BookID
                    WHERE ub.UsersID = ? AND ub.ReadStatus IN ('okundu', 'Okundu', 'okudu', 'Okudu')
                    ORDER BY ub.BookID DESC
                    """,
                    (user_id,)
                )
                rows = cursor.fetchall()
            except Exception:
                rows = []

        for r in rows:
            image_path = getattr(r, 'BookImage', None)
            if image_path:
                image_path = os.path.basename(image_path)
                if not image_path.startswith(('http://', 'https://', '/')):
                    image_path = f"/static/images/books/{image_path}"

            # Comment information
            comment_text = getattr(r, 'CommentText', None)
            comment_date = getattr(r, 'CommentDate', None)
            has_comment = getattr(r, 'HasComment', 0)
            
            if has_comment and comment_text:
                comment_status = 'Commented'
                review_text = comment_text
                review_date = comment_date
            else:
                comment_status = 'No comment yet'
                review_text = None
                review_date = None

            books.append({
                'BookID': getattr(r, 'BookID', None),
                'BookName': getattr(r, 'BookTitle', None),
                'BookAuthor': getattr(r, 'AuthorFullName', None),
                'BookImagePath': image_path,
                'UserRating': getattr(r, 'BookRaiting', None),
                'CommentStatus': comment_status,
                'ReviewText': review_text,
                'ReviewDate': review_date,
                'HasComment': has_comment,
            })

        return render_template('read.html', user=current_user, books=books)
    except Exception as e:
        import traceback
        print("My Read Books hatasi:", e)
        traceback.print_exc()
        flash("Okunan kitaplar yuklenirken hata olustur.", category="error")
        return render_template('read.html', user=current_user, books=[])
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
        review_text = request.form.get('reviewText', '').strip()
        rating = request.form.get('rating')
        
        # Türkçe karakterler için encoding düzeltmesi
        if isinstance(review_text, str):
            try:
                review_text = review_text.encode('utf-8').decode('utf-8')
            except:
                pass
        
        # DEBUG
        print(f"\n{'='*60}")
        print(f"[DEBUG POST] book_id={book_id}")
        print(f"[DEBUG POST] Form keys: {request.form.keys()}")
        print(f"[DEBUG POST] reviewText (raw): '{request.form.get('reviewText', '')}'")
        print(f"[DEBUG POST] reviewText (stripped): '{review_text}'")
        print(f"[DEBUG POST] reviewText length: {len(review_text)}")
        print(f"[DEBUG POST] rating: '{rating}'")
        print(f"{'='*60}\n")
        
        # Validasyon
        if not rating:
            print("[VALIDATION] FAIL: No rating")
            flash("Lütfen puan seçiniz.", category="error")
        elif not review_text:
            print("[VALIDATION] FAIL: Empty review_text")
            flash("Yorum yazınız. Boş yorum gönderilemez.", category="error")
        elif len(review_text) < 10:
            print(f"[VALIDATION] FAIL: Too short ({len(review_text)} < 10)")
            flash("Yorum en az 10 karakter olmalıdır.", category="error")
        else:
            print("[VALIDATION] PASS: All checks ok")
            conn = None
            try:
                conn = open_connection()
                cursor = conn.cursor()
                
                # Kullanıcının ID'sini al
                user_id = int(current_user.id)
                
                # ✅ STORED PROCEDURE kullan: dbo.usp_AddBookReview
                rating_val = float(rating)
                
                print(f"[DEBUG] Yorum ekleniyor: book_id={book_id}, user_id={user_id}, rating={rating_val}")
                print(f"[DEBUG] Yorum metni: {review_text.strip()[:50] if review_text else 'Boş'}...")
                
                try:
                    now = datetime.now()
                    
                    # Önce mevcut yorum olup olmadığını kontrol et
                    cursor.execute(
                        "SELECT BookID FROM dbo.UsersBook WHERE UsersID = ? AND BookID = ?",
                        (user_id, book_id)
                    )
                    existing = cursor.fetchone()
                    
                    if existing:
                        # Mevcut kayıt varsa UPDATE
                        cursor.execute(
                            """UPDATE dbo.UsersBook 
                            SET Comment = ?, Score = ?, CommentDate = ?, ReadStatus = 'okundu'
                            WHERE UsersID = ? AND BookID = ?""",
                            (review_text, rating_val, now, user_id, book_id)
                        )
                    else:
                        # Yok ise INSERT
                        cursor.execute(
                            """INSERT INTO dbo.UsersBook (UsersID, BookID, Comment, Score, CommentDate, ReadStatus)
                            VALUES (?, ?, ?, ?, ?, 'okundu')""",
                            (user_id, book_id, review_text, rating_val, now)
                        )
                    
                    # ✅ CommentCount trigger tarafından otomatik güncellenecek
                    conn.commit()
                    print(f"[DEBUG] Yorum başarıyla eklendi: book_id={book_id}, user_id={user_id}")
                    flash("Yorumunuz başarıyla eklendi!", category="success")
                    return redirect(url_for('views.book_details', book_id=book_id))
                
                except Exception as e:  
                    print(f"❌ Yorum ekleme hatası: {e}")
                    import traceback
                    traceback.print_exc()
                    print(f"Exception details: {str(e)}")
                    flash(f"Yorum eklenirken hata oluştu: {str(e)}", category="error")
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
            "SELECT BookID, BookName, BookAuthor, BookImagePath, BookPublishDate AS PublishDate, ISBN_No, AverageRating AS AverageScore, BookSummary, CommentCount FROM dbo.vw_BookDetails WHERE BookID = ?",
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
                'BookSummary': row.BookSummary,
                'CommentCount': row.CommentCount,
            }
        
        if not book:
            flash("Kitap bulunamadı.", category="error")
            return redirect(url_for('views.home'))
        
        # ✅ Kullanıcının kitabı okuma durumunu kontrol et
        user_id = int(current_user.id)
        book_status = 'Okunmadı'  # Default: not read
        try:
            cursor.execute(
                """
                SELECT TOP 1 ReadStatus FROM dbo.UsersBook 
                WHERE UsersID = ? AND BookID = ?
                """,
                (user_id, book_id)
            )
            status_row = cursor.fetchone()
            if status_row:
                read_status = getattr(status_row, 'ReadStatus', None)
                if read_status:
                    read_status_lower = read_status.strip().lower()
                    if read_status_lower == 'okundu':
                        book_status = 'Okundu'
                    else:
                        book_status = 'Okunmadı'
            print(f"[DEBUG] Book status for user {user_id}, book {book_id}: {book_status}")
        except Exception as status_err:
            print(f"[DEBUG] Status check error: {status_err}")
        
        # ✅ vw_BookReviews view'ından yorumları çek
        cursor.execute(
            """
            SELECT 
                UsersID,
                BookID,
                ReviewText,
                ReviewDate,
                Score,
                UserNickName,
                UserName,
                UserSurname
            FROM dbo.vw_BookReviews
            WHERE BookID = ?
            ORDER BY ReviewDate DESC
            """,
            (book_id,)
        )
        reviews_rows = cursor.fetchall()
        reviews = []
        for r in reviews_rows:
            review_text = getattr(r, 'ReviewText', None)
            
            # Encoding düzeltmesi
            if review_text and isinstance(review_text, str):
                try:
                    # UTF-8 encoding hatası varsa düzelt
                    review_text = review_text.encode('latin-1').decode('utf-8')
                except:
                    pass
            
            reviews.append({
                'ReviewID': getattr(r, 'UsersID', None),
                'ReviewText': review_text,
                'ReviewDate': getattr(r, 'ReviewDate', None),
                'Score': getattr(r, 'Score', None),
                'UserNickName': getattr(r, 'UserNickName', None),
                'UserName': getattr(r, 'UserName', None),
                'UserSurname': getattr(r, 'UserSurname', None),
            })
        
        # ✅ CommentCount'u gerçek yorum sayısından al (VIEW'den değil)
        comment_count = len(reviews)
        book['CommentCount'] = comment_count
        book['UserReadStatus'] = book_status  # Kitabın okuma durumunu ekle
        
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


# =============================================
# ACCOUNT/PROFILE PAGE
# =============================================
@views.route('/account')
@login_required
def account():
    """Display user account/profile page with basic info."""
    return render_template('account.html', user=current_user)


@views.route('/account/change-password', methods=['POST'])
@login_required
def change_password():
    """Change password using usp_UpdateUserPassword stored procedure."""
    from werkzeug.security import check_password_hash, generate_password_hash
    
    old_password = request.form.get('oldPassword')
    new_password = request.form.get('newPassword')
    confirm_password = request.form.get('confirmPassword')
    
    # Validation
    if not old_password or not new_password or not confirm_password:
        flash("Tüm alanları doldurun.", category="error")
        return redirect(url_for('views.account'))
    
    if new_password != confirm_password:
        flash("Yeni şifreler eşleşmiyor.", category="error")
        return redirect(url_for('views.account'))
    
    if len(new_password) < 7:
        flash("Yeni şifre en az 7 karakter olmalıdır.", category="error")
        return redirect(url_for('views.account'))
    
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        user_id = int(current_user.id)
        
        # Veritabanından mevcut şifreyi çek
        cursor.execute("SELECT PasswordHash FROM vw_UserLogin WHERE UsersID = ?", (user_id,))
        row = cursor.fetchone()
        
        if not row:
            flash("Kullanıcı bulunamadı.", category="error")
            return redirect(url_for('views.account'))
        
        current_password_hash = row[0]
        
        # Bytes ise decode et
        if isinstance(current_password_hash, (bytes, bytearray)):
            current_password_hash = current_password_hash.decode('utf-8', errors='ignore')
        
        # Padding varsa temizle
        if isinstance(current_password_hash, str):
            current_password_hash = current_password_hash.rstrip()
        
        # Eski şifreyi kontrol et
        if not check_password_hash(current_password_hash, old_password):
            flash("Eski şifre hatalı.", category="error")
            return redirect(url_for('views.account'))
        
        # Yeni şifreyi hash'le
        new_password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')
        
        # Call stored procedure: usp_UpdateUserPassword
        # Expects: @UserID, @NewPasswordHash
        cursor.execute(
            "EXEC dbo.usp_UpdateUserPassword ?, ?",
            (user_id, new_password_hash)
        )
        conn.commit()
        
        flash("Şifreniz başarıyla değiştirildi!", category="success")
        return redirect(url_for('views.account'))
        
    except Exception as e:
        import traceback
        print(f"❌ Şifre değiştirme hatası: {e}")
        traceback.print_exc()
        flash("Şifre değiştirilemedi. Lütfen tekrar deneyin.", category="error")
        return redirect(url_for('views.account'))
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


@views.route('/account/reset-password', methods=['POST'])
@login_required
def reset_password():
    """Reset password (admin/verified flow) using usp_UpdateUserPassword."""
    from werkzeug.security import generate_password_hash
    
    new_password = request.form.get('resetPassword')
    confirm_password = request.form.get('confirmResetPassword')
    
    # Validation
    if not new_password or not confirm_password:
        flash("Tüm alanları doldurun.", category="error")
        return redirect(url_for('views.account'))
    
    if new_password != confirm_password:
        flash("Şifreler eşleşmiyor.", category="error")
        return redirect(url_for('views.account'))
    
    if len(new_password) < 7:
        flash("Yeni şifre en az 7 karakter olmalıdır.", category="error")
        return redirect(url_for('views.account'))
    
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        user_id = int(current_user.id)
        
        # Yeni şifreyi hash'le
        new_password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')
        
        # Call stored procedure: usp_UpdateUserPassword
        # Expects: @UserID, @NewPasswordHash
        cursor.execute(
            "EXEC dbo.usp_UpdateUserPassword ?, ?",
            (user_id, new_password_hash)
        )
        conn.commit()
        
        flash("Şifreniz sıfırlandı!", category="success")
        return redirect(url_for('views.account'))
        
    except Exception as e:
        import traceback
        print(f"❌ Şifre sıfırlama hatası: {e}")
        traceback.print_exc()
        flash("Şifre sıfırlanamadı. Lütfen tekrar deneyin.", category="error")
        return redirect(url_for('views.account'))
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass


# =============================================
# ADD TO READ LIST
# =============================================
@views.route('/add-to-read/<int:book_id>', methods=['POST'])
@login_required
def add_to_read(book_id):
    """Add book to user's To-Read list via stored procedure.

    Calls dbo.usp_AddBookToReadList(@UsersID, @BookID), which writes to
    dbo.UsersBook with ReadStatus = 'okunacak'. Returns procedure's
    Success/Message in JSON. """
    conn = None
    try:
        user_id = int(current_user.id)

        conn = open_connection()
        cursor = conn.cursor()

        # Execute stored procedure (return Success/Message)
        try:
            cursor.execute("EXEC dbo.usp_AddBookToReadList ?, ?", (user_id, book_id))
            conn.commit()
            print("[DEBUG] usp_AddBookToReadList executed and committed")
        except Exception as exec_err:
            # Gracefully return error to UI instead of 500
            print(f"[ERROR] Procedure execution failed: {exec_err}")
            return jsonify({
                'success': False,
                'message': f'Prosedür çalıştırılamadı: {exec_err}'
            }), 200

        # Kitabın okunacak listesine eklenip eklenmediğini kontrol et (vw_UserToReadBooks view'ı kullan)
        success = False
        message = 'İşlem tamamlandı.'
        try:
            cursor.execute(
                "SELECT TOP 1 BookID FROM dbo.vw_UserToReadBooks WHERE UsersID = ? AND BookID = ?",
                (user_id, book_id)
            )
            result = cursor.fetchone()
            if result:
                success = True
                message = 'Kitap okunacaklar listesine eklendi!'
                print(f"✅ Kitap okunacaklar listesine eklendi: book_id={book_id}")
            else:
                success = False
                message = 'Kitap okunacaklar listesine eklenemedi'
        except Exception as check_err:
            print(f"❌ Status kontrol hatası: {check_err}")

        # Always return 200 so frontend displays toast instead of error catch
        return jsonify({'success': success, 'message': message}), 200

    except Exception as e:
        import traceback
        print(f"❌ Okunacaklar listesine ekleme hatası: {e}")
        traceback.print_exc()

        return jsonify({
            'success': False,
            'message': 'Bir hata oluştu. Lütfen tekrar deneyin.'
        }), 500
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
