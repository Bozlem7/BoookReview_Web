from website.database import open_connection

USER_ID = 39   # replace with real UsersID
BOOK_ID = 15065  # replace with real BookID


def main():
    conn = open_connection()
    cur = conn.cursor()

    print('--- UsersBook row ---')
    cur.execute('SELECT * FROM dbo.UsersBook WHERE UsersID = ? AND BookID = ?', (USER_ID, BOOK_ID))
    rows = cur.fetchall()
    print(rows)

    print('\n--- vw_UserReadBooks_Summary rows for this user ---')
    try:
        cur.execute('SELECT * FROM dbo.vw_UserReadBooks_Summary WHERE UserID = ?', (USER_ID,))
        vrows = cur.fetchall()
        print('count:', len(vrows))
        for r in vrows[:10]:
            print(r)
    except Exception as e:
        print('vw_UserReadBooks_Summary query failed:', e)

    print('\n--- vw_UserReadBooks_Summary rows for this book ---')
    try:
        # The summary view may not expose BookID; resolve the book title first and query by title
        try:
            cur.execute('SELECT BookName FROM dbo.Book WHERE BookID = ?', (BOOK_ID,))
            bn = cur.fetchone()
            book_name = bn[0] if bn else None
        except Exception:
            book_name = None

        if book_name:
            cur.execute('SELECT * FROM dbo.vw_UserReadBooks_Summary WHERE BookTitle = ?', (book_name,))
            brow = cur.fetchall()
        else:
            brow = []

        print('count:', len(brow))
        for r in brow[:10]:
            print(r)
    except Exception as e:
        print('vw_UserReadBooks_Summary query failed:', e)

    conn.close()


if __name__ == '__main__':
    main()
