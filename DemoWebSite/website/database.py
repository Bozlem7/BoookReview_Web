# -*- coding: utf-8 -*-
import pyodbc

def open_connection():
    # Sunucu adı (örnek: localhost, 127.0.0.1,1433 veya CANMANALIMANI\\SQLEXPRESS)
    server = "CANMANALIMAN"         # gerekirse "CANMANALIMANI\\SQLEXPRESS" veya "127.0.0.1,1433" yap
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
    conn = pyodbc.connect(conn_string)
    
    # ✅ Türkçe karakterler için encoding ayarı (errors parametresi olmadan)
    conn.setdecoding(pyodbc.SQL_CHAR, encoding='cp1254')      # CHAR/VARCHAR
    conn.setdecoding(pyodbc.SQL_WCHAR, encoding='utf-16le')   # NCHAR/NVARCHAR
    conn.setencoding(encoding='utf-8')
    return conn