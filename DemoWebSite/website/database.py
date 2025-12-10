import pyodbc

def open_connection():
    # Sunucu adı (örnek: localhost, 127.0.0.1,1433 veya CANMANALIMANI\\SQLEXPRESS)
    server = "127.0.0.1,1433"         # gerekirse "CANMANALIMANI\\SQLEXPRESS" veya "127.0.0.1,1433" yap
    # Veritabanı adı
    database = "BookReviewDB"

    # Connection string (DRIVER kısmını f-string yapma, süslü parantez bozulur)
    conn_string = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )

    return pyodbc.connect(conn_string)