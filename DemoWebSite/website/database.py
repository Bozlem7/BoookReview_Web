# -*- coding: utf-8 -*-
import pyodbc
# import socket  # Uncomment if using automatic hostname detection (see line 30-33)

def open_connection():
    """
    SQL Server bağlantısı oluşturur.
    
    ÖNEMLİ NOTLAR:
    - PC adı değiştiğinde SSL sertifika hatası alabilirsiniz
    - Bu durumda aşağıdaki çözümlerden birini uygulayın:
      1. SERVER değişkenini yeni PC adınıza güncelleyin
      2. SERVER = "localhost" veya "127.0.0.1" kullanın (önerilir)
      3. Otomatik hostname algılaması kullanın
    
    SSL/Sertifika Ayarları:
    - Encrypt=yes: Veri şifreleme aktif (güvenli)
    - TrustServerCertificate=yes: Kendi imzalı sertifikalara güvenir
    - Bu ayarlar yerel SQL Server için PC adı değişikliklerinde sorun çıkarmaz
    """
    
    # Sunucu adı - Aşağıdaki seçeneklerden birini kullanabilirsiniz:
    # Seçenek 1: Manuel olarak PC adınızı yazın (PC adı değişirse güncellemeniz gerekir)
    # server = "CANMANALIMAN"
    
    # Seçenek 2: Localhost kullanın (önerilir - PC adından bağımsız - EN GÜVENLİ)
    server = "localhost"
    
    # Seçenek 3: Otomatik hostname algılama (cross-platform)
    # try:
    #     server = socket.gethostname()
    # except Exception:
    #     server = "localhost"
    
    # SQL Server instance kullanıyorsanız şu formatta yazın: "SERVER\\SQLEXPRESS"
    # Örnek: server = "localhost\\SQLEXPRESS"
    
    # Veritabanı adı
    database = "BookReviewDB"

    # Connection string (DRIVER kısmını f-string yapma, süslü parantez bozulur)
    # TrustServerCertificate=yes ile kendi imzalı sertifikalara güveniyoruz
    # Bu sayede PC adı değişse bile bağlantı çalışır
    conn_string = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "Encrypt=yes;"  # Veri şifreleme aktif (güvenlik için önerilir)
        "TrustServerCertificate=yes;"  # Kendi imzalı sertifikalara güvenir (PC adı değişikliğinde gerekli)
    )
    conn = pyodbc.connect(conn_string)
    
    # ✅ Türkçe karakterler için encoding ayarı (errors parametresi olmadan)
    conn.setdecoding(pyodbc.SQL_CHAR, encoding='cp1254')      # CHAR/VARCHAR
    conn.setdecoding(pyodbc.SQL_WCHAR, encoding='utf-16le')   # NCHAR/NVARCHAR
    conn.setencoding(encoding='utf-8')
    return conn