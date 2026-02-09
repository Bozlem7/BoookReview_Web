# -*- coding: utf-8 -*-
import pyodbc

def open_connection():
    server = "CANMANALIMAN"
    database = "BookReviewDB"
    
    conn_string = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )
    conn = pyodbc.connect(conn_string)
    conn.setdecoding(pyodbc.SQL_CHAR, encoding='cp1254')
    conn.setdecoding(pyodbc.SQL_WCHAR, encoding='utf-16le')
    conn.setencoding(encoding='utf-8')
    return conn

def create_favorite_books_view():
    """View oluşturur ve test eder"""
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # Mevcut view varsa sil
        print("✓ View kontrol ediliyor...")
        cursor.execute("""
            IF OBJECT_ID('dbo.vw_UserFavoriteBooks', 'V') IS NOT NULL
                DROP VIEW dbo.vw_UserFavoriteBooks;
        """)
        conn.commit()
        print("✓ Eski view temizlendi (varsa)")
        
        # Yeni view oluştur
        print("✓ Yeni view oluşturuluyor: dbo.vw_UserFavoriteBooks")
        cursor.execute("""
            CREATE VIEW dbo.vw_UserFavoriteBooks AS
            SELECT
                BookID,
                BookName,
                BookAuthor,
                BookImagePath,
                AverageScore,
                CommentCount
            FROM dbo.vw_AllBooks
            WHERE AverageScore >= 8
        """)
        conn.commit()
        print("✅ View başarıyla oluşturuldu!")
        
        # Test query
        print("\n" + "="*60)
        print("TEST SORGUSU - vw_UserFavoriteBooks İçeriği:")
        print("="*60)
        cursor.execute("""
            SELECT TOP 10
                BookID,
                BookName,
                BookAuthor,
                AverageScore,
                CommentCount
            FROM dbo.vw_UserFavoriteBooks
            ORDER BY AverageScore DESC, BookID DESC
        """)
        
        rows = cursor.fetchall()
        if rows:
            print(f"\n📚 Toplam {len(rows)} favori kitap bulundu (ilk 10):\n")
            for i, row in enumerate(rows, 1):
                print(f"{i}. {row.BookName} | Yazar: {row.BookAuthor} | Puan: {row.AverageScore} | Yorum: {row.CommentCount}")
        else:
            print("\n⚠️ Henüz AverageScore >= 8 olan kitap yok!")
        
        print("\n" + "="*60)
        print("✅ VIEW BAŞARIYLA OLUŞTURULDU VE TEST EDİLDİ!")
        print("="*60)
        
    except Exception as e:
        print(f"❌ Hata: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    create_favorite_books_view()
