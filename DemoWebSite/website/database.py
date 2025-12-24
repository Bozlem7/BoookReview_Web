# -*- coding: utf-8 -*-
import pyodbc
import os

def open_connection():
    """
    SQL Server bağlantısı oluşturur.
    
    ÖNEMLİ NOTLAR:
    - PC adı değiştiğinde SSL sertifika hatası alabilirsiniz
    - Bu durumda aşağıdaki çözümlerden birini uygulayın:
      1. SERVER değişkenini yeni PC adınıza güncelleyin
      2. SERVER = "localhost" veya "127.0.0.1" kullanın
      3. SERVER = os.environ.get('COMPUTERNAME', 'localhost') kullanın (otomatik)
    
    SSL/Sertifika Ayarları:
    - Encrypt=no: Şifreleme kapalı (yerel geliştirme için önerilir)
    - TrustServerCertificate=yes: Kendi imzalı sertifikalara güvenir
    - Bu ayarlar yerel SQL Server için güvenlidir
    """
    
    # Sunucu adı - Aşağıdaki seçeneklerden birini kullanabilirsiniz:
    # Seçenek 1: Manuel olarak PC adınızı yazın (PC adı değişirse güncellemeniz gerekir)
    # server = "CANMANALIMAN"
    
    # Seçenek 2: Localhost kullanın (önerilir - PC adından bağımsız)
    # server = "localhost"
    
    # Seçenek 3: Otomatik PC adı algılama (en esnek çözüm - önerilir)
    server = os.environ.get('COMPUTERNAME', 'localhost')
    
    # SQL Server instance kullanıyorsanız şu formatta yazın: "SERVER\\SQLEXPRESS"
    # Örnek: server = f"{os.environ.get('COMPUTERNAME', 'localhost')}\\SQLEXPRESS"
    
    # Veritabanı adı
    database = "BookReviewDB"

    # Connection string (DRIVER kısmını f-string yapma, süslü parantez bozulur)
    # Yerel geliştirme için Encrypt=no kullanarak SSL sertifika sorunlarını önlüyoruz
    conn_string = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "Encrypt=no;"  # Yerel geliştirme için şifreleme kapalı (SSL sertifika hatası önlenir)
        "TrustServerCertificate=yes;"  # Kendi imzalı sertifikalara güvenir (yedek güvenlik)
    )
    conn = pyodbc.connect(conn_string)
    
    # ✅ Türkçe karakterler için encoding ayarı (errors parametresi olmadan)
    conn.setdecoding(pyodbc.SQL_CHAR, encoding='cp1254')      # CHAR/VARCHAR
    conn.setdecoding(pyodbc.SQL_WCHAR, encoding='utf-16le')   # NCHAR/NVARCHAR
    conn.setencoding(encoding='utf-8')
    return conn