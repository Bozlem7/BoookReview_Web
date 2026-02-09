# -*- coding: utf-8 -*-
"""
Test script - Arama işlevini kontrol et
"""
import sys
sys.path.insert(0, r'C:\GitHub\BoookReview_Web\DemoWebSite')

from website.database import open_connection

def test_search():
    conn = None
    try:
        conn = open_connection()
        cursor = conn.cursor()
        
        # Test sorgusu
        search_term = "%Dostoyevski%"
        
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
        print(f"✅ Arama sonucu: {len(rows)} kitap bulundu")
        
        for i, r in enumerate(rows[:5], 1):
             print(f"{i}. {r.BookName} - {r.BookAuthor} (Puan: {r.AverageScore})")
        
    except Exception as e:
        print(f"❌ Hata: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    test_search()
