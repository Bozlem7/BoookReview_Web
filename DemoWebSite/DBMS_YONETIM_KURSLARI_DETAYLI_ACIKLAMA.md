# VERİTABANI YÖNETİM SİSTEMLERİ (DBMS) - PROJEDE KULLANILAN KAVRAMLAR VE DETAYLI AÇIKLAMALAR

---

## 1. VERİTABANı TASARIMI VE NORMALIZASYON

### 1.1 Veritabanı Nedir?
**Veritabanı**, örgütlü, ilişkili ve yapılandırılmış veriler topluluğudur. Bu projede:
- **SQL Server** üzerinde **BookReviewDB** adında merkezi bir veritabanı vardır
- Tüm kitap, kullanıcı, yorum ve okuma durumu bilgileri burada tutulur
- İlişkisel model (Relational Model) kullanılır

### 1.2 Normalizasyon Seviyeleri - 3NF (Third Normal Form)

Bu proje **3. Normal Form (3NF)** tasarımını kullanmıştır. Bunun anlamı:

#### **1NF (Birinci Normal Form) - Atomik Veri**
```
YANLIŞŞ:
User Tablosu
│
├─ UserID: 1
├─ Name: "Ahmet Yılmaz"
├─ Phones: "05551234567, 05559876543"  ❌ Çoklu değer (atomik değil)
└─ Addresses: "İstanbul, Ankara"       ❌ Çoklu değer (atomik değil)

DOĞRU (1NF):
User Tablosu
├─ UserID: 1
├─ FirstName: "Ahmet"
├─ LastName: "Yılmaz"

UserPhone Tablosu (ayrı tablo)
├─ PhoneID: 1
├─ UserID: 1
└─ Phone: "05551234567"
```

**Bu Projede 1NF Uygulaması:**
```
✅ Book Tablosu (Atomik):
   - BookID (sayı)
   - BookName (metin)
   - BookAuthor (metin)
   - BookImagePath (dosya yolu)
   - CreateDate (tarih)

❌ OLMADI: BookName içinde "Yazar, İlişkili Kitaplar, Kategoriler" karışık
```

#### **2NF (İkinci Normal Form) - Fonksiyonel Bağımlılık Yok**

2NF şunun kuralını koyar: **Her non-key attribute tamamen Primary Key'e bağlı olmalı.**

```
YANLIŞŞ:
UsersBook Tablosu (Composite PK: UsersID + BookID)
│
├─ UsersID (FK)
├─ BookID (FK)
├─ ReadStatus: "okundu"
├─ Score: 8.5
├─ BookAuthor: "Orhan Pamuk"  ❌ Yalnızca BookID'ye bağlı (UsersID'ye değil)
└─ BookName: "Snow"           ❌ Yalnızca BookID'ye bağlı (UsersID'ye değil)

DOĞRU (2NF):
UsersBook Tablosu (FK referansları kapat)
├─ UsersID (FK) → Users
├─ BookID (FK) → Book
├─ ReadStatus
├─ Score
└─ ReviewDate

Book Tablosu (ayrı)
├─ BookID (PK)
├─ BookName
└─ BookAuthor
```

**Bu Projede 2NF Uygulaması: ✅ UYGULANMIŞ**
```python
# UsersBook tablosu sadece ilişki bilgisini tutar
UsersBook:
  - UsersID (FK → Users.UsersID)
  - BookID (FK → Book.BookID)
  - ReadStatus: 'okunacak' | 'okuyorum' | 'okundu'
  - Score: 0-10
  - ReviewText: Yorum
  - ReadingStartDate: Okumaya başlama tarihi
  - ReadingFinishDate: Okumayı bitirme tarihi

# Kitap bilgisi ayrı tabloda
Book:
  - BookID (PK)
  - BookName
  - BookAuthor
  - BookImagePath
  - CreateDate
```

#### **3NF (Üçüncü Normal Form) - Transitive Dependency Yok**

3NF şunun kuralını koyar: **Non-key attributes birbirinden bağımsız olmalı, sadece Primary Key'e bağlı olmalı.**

```
YANLIŞŞ:
Employee Tablosu
│
├─ EmployeeID (PK)
├─ Name: "Ahmet"
├─ DepartmentID: 2
└─ DepartmentName: "İnsan Kaynakları"  ❌ Transitive: 
                                        DepartmentName → DepartmentID → EmployeeID
                                        (DepartmentName diğer employees için tekrar ediyor)

DOĞRU (3NF):
Employee Tablosu
├─ EmployeeID (PK)
├─ Name
└─ DepartmentID (FK)

Department Tablosu (ayrı)
├─ DepartmentID (PK)
└─ DepartmentName
```

**Bu Projede 3NF Uygulaması: ✅ UYGULANMIŞ**
```
Book Tablosu:
  - BookID (PK)
  - BookName
  - BookAuthor
  - BookImagePath
  - CreateDate

UsersBook Tablosu:
  - UsersBook_ID (PK)
  - UsersID (FK) → Users
  - BookID (FK) → Book
  - ReadStatus
  - Score
  - ReviewText
  - ReadingStartDate
  - ReadingFinishDate

BookComment Tablosu (AYRIŞTIRILMIŞ):
  - CommentID (PK)
  - BookID (FK) → Book
  - UsersID (FK) → Users
  - CommentText
  - CommentScore
  - CreateDate
```

**3NF'in avantajları:**
- ✅ Veri tekrarı minimumdir (storage tasarrufu)
- ✅ Update anomalileri azalır (bir yerde değiştirince hepsinde değişir)
- ✅ Delete anomalileri azalır
- ✅ Insert anomalileri azalır

---

## 2. VERİ BÜTÜNLÜĞÜ (Data Integrity) KIYASLAMA

Veritabanı tasarımında veri kalitesi ve doğruluğu çok önemlidir. Bu proje üç tip bütünlük mekanizması kullanmıştır:

### 2.1 Varlık Bütünlüğü (Entity Integrity)
**Kural:** Her tablada benzersiz bir Primary Key olmalı ve NULL olamaz.

```sql
-- BOOK TABLOSU (Entity Integrity)
CREATE TABLE Book (
    BookID INT PRIMARY KEY IDENTITY(1,1),  ← Unique, Auto-increment
    BookName VARCHAR(255) NOT NULL,         ← Boş olamaz
    BookAuthor VARCHAR(255),
    BookImagePath VARCHAR(500),
    CreateDate DATETIME DEFAULT GETDATE()  ← Otomatik tarih
);

-- RESULT: Her kitabın benzersiz bir ID'si var, NULL olamaz
```

**Bu Projede Uygulaması:**
```python
# views.py - Veri eklerken kontrol
if not book_id:
    flash('Lütfen bir kitap seçin.', 'error')  # NULL kontrol
    return render_template(...)

if not rating:
    flash('Değerlendirme zorunludur.', 'error')  # NULL kontrol
```

### 2.2 Referanssal Bütünlük (Referential Integrity)
**Kural:** Foreign Key, parent tabloda var olan bir record'a işaret etmelidir.

```sql
-- YANLIŞŞ: Referanssal bütünlük ihlali
UsersBook tablosuna:
  - UsersID: 999 (Bu ID Users tablosunda yok!)  ❌
  - BookID: 500 (Bu ID Book tablosunda yok!)    ❌

-- DOĞRU: Foreign Key Constraint
CREATE TABLE UsersBook (
    UsersBook_ID INT PRIMARY KEY IDENTITY(1,1),
    UsersID INT NOT NULL,
    BookID INT NOT NULL,
    ReadStatus VARCHAR(50),
    
    FOREIGN KEY (UsersID) REFERENCES Users(UsersID),
    FOREIGN KEY (BookID) REFERENCES Book(BookID)
);

-- SQL Server otomatik olarak kontrol eder:
-- Eğer Users tablosunda UserID yoksa INSERT başarısız olur!
```

**Bu Projede Kontrol Örneği:**
```python
@views.route('/start-reading', methods=['POST'])
def start_reading():
    # Kullanıcı var mı kontrol et
    user_id = int(current_user.id)  ← Login kontrolü
    
    # Kitap var mı kontrol et
    cursor.execute("SELECT BookID FROM Book WHERE BookID = ?", (book_id,))
    if not cursor.fetchone():
        flash('Kitap bulunamadı.', 'error')  ← Referanssal kontrol
        return ...
    
    # Eğer geçerse, Foreign Key constraint da çalışır
    cursor.execute(
        "INSERT INTO UsersBook (UsersID, BookID, ReadStatus) VALUES (?, ?, ?)",
        (user_id, book_id, 'okuyorum')
    )
```

### 2.3 Alan Bütünlüğü (Domain Integrity)
**Kural:** Her alan geçerli veri tipine ve değerlere sahip olmalıdır.

```sql
-- DOĞRU: Domain Integrity Constraints
CREATE TABLE UsersBook (
    UsersBook_ID INT PRIMARY KEY,
    UsersID INT,
    BookID INT,
    ReadStatus VARCHAR(50) 
        CHECK (ReadStatus IN ('okunacak', 'okuyorum', 'okundu')),  ← Sadece bu 3 değer
    Score FLOAT 
        CHECK (Score >= 0 AND Score <= 10),  ← 0-10 arası
    ReviewText VARCHAR(5000),
    ReadingStartDate DATETIME,
    ReadingFinishDate DATETIME
        CHECK (ReadingFinishDate >= ReadingStartDate)  ← Bitirme > Başlama
);

-- YANLIŞŞ:
INSERT INTO UsersBook (ReadStatus) VALUES ('random_text');  ❌ Hata verir!
INSERT INTO UsersBook (Score) VALUES (15);                  ❌ Hata verir!
INSERT INTO UsersBook (Score) VALUES (-5);                  ❌ Hata verir!
```

**Bu Projede Uygulaması:**
```python
# complete_book() fonksiyonunda
try:
    rating_val = float(rating)  ← Sayı mı kontrol et
except Exception:
    flash('Geçersiz puan değeri.', 'error')
    return ...

# 0-10 aralığı kontrol et
if not (0 <= rating_val <= 10):
    flash('Puan 0-10 arasında olmalıdır.', 'error')
    return ...

# ReadStatus değerleri kontrol et
if ReadStatus not in ('okunacak', 'okuyorum', 'okundu'):
    flash('Geçersiz durum.', 'error')
    return ...
```

---

## 3. İLİŞKİLER (RELATIONSHIPS) - ER MODELI

Veri tabanında tablolar arasındaki ilişkiler 3 türdür:

### 3.1 One-to-One (1:1) İlişki

```
USER:
┌─────────────┐
│ UsersID (PK)│
├─────────────┤
│ UserMail    │
│ PasswordHash│
│ FirstName   │
│ CreateDate  │
└─────────────┘
      │
      │ 1:1 (Her user'ın 1 profili)
      │
┌──────────────────────┐
│ UserProfile (PK)     │
├──────────────────────┤
│ ProfileID            │
│ UsersID (FK, UNIQUE) │ ← UNIQUE: Her user için sadece 1
│ Bio                  │
│ ProfileImage         │
│ LastLogin            │
└──────────────────────┘
```

**Bu Projede 1:1 İlişki: KULLANILMADI**

### 3.2 One-to-Many (1:M) İlişki

```
BOOK (1):
┌─────────┐
│ BookID  │────┐
├─────────┤    │
│ BookName│    │
│ Author  │    │ 1:M (1 kitabın çok açıklaması/yorumu)
└─────────┘    │
               │
        ┌──────────────────┐
        │ BookComment (M)  │
        ├──────────────────┤
        │ CommentID (PK)   │
        │ BookID (FK) ←────┼─── Aynı BookID birçok kez olabilir
        │ UsersID (FK)     │
        │ CommentText      │
        │ CommentScore     │
        └──────────────────┘
```

**SQL Tanımı:**
```sql
CREATE TABLE BookComment (
    CommentID INT PRIMARY KEY,
    BookID INT NOT NULL,
    UsersID INT NOT NULL,
    CommentText VARCHAR(MAX),
    CommentScore FLOAT,
    
    FOREIGN KEY (BookID) REFERENCES Book(BookID)
        ON DELETE CASCADE  ← Kitap silinirse yorumlar da silinir
);
```

**Bu Projede 1:M İlişkiler:**

1. **Book → BookComment (1:M)**
   - 1 kitabın 0 yada çok yorumu olabilir
   - Yorum siliş işlemi: `DELETE FROM BookComment WHERE BookID = ?`

2. **Book → UsersBook (1:M)**
   - 1 kitabı birçok kullanıcı okuyabilir
   - View'de AverageScore hesaplanırken: `AVG(Score)` tüm kullanıcıların puanları

3. **Users → BookComment (1:M)**
   - 1 kullanıcı çok kitaba yorum yazabilir

4. **Users → UsersBook (1:M)**
   - 1 kullanıcı çok kitap okuyabilir

### 3.3 Many-to-Many (M:M) İlişki

```
USERS (M):                              BOOK (M):
┌───────────┐                          ┌──────────┐
│ UsersID   │─┐                    ┌───│ BookID   │
├───────────┤ │                    │   ├──────────┤
│ UserMail  │ │ M:M                │   │ BookName │
│ Password  │ │ (1 user çok kitap)│   │ Author   │
└───────────┘ │                    │   └──────────┘
              │                    │
         ┌────────────────────────┐
         │  UsersBook (Join Tbl)  │
         ├────────────────────────┤
         │ UsersBook_ID (PK)      │
         │ UsersID (FK) ────────┐ │
         │ BookID (FK) ─────┐   │ │
         │ ReadStatus       │   │ │
         │ Score            │   │ │
         │ ReviewText       │   │ │
         │ ReadingStartDate │   │ │
         └────────────────────┐ │
                    ┌─────────┘ │
                    └───────────┘

M:M ilişkisine ek attribute'ler ekledik:
- ReadStatus (okunacak/okuyorum/okundu)
- Score (0-10)
- ReviewText (Özet yorum)
- ReadingStartDate/FinishDate (Zaman bilgisi)
```

**SQL Tanımı:**
```sql
CREATE TABLE UsersBook (
    UsersBook_ID INT PRIMARY KEY IDENTITY(1,1),
    UsersID INT NOT NULL,
    BookID INT NOT NULL,
    ReadStatus VARCHAR(50),
    Score FLOAT,
    ReviewText VARCHAR(MAX),
    ReadingStartDate DATETIME,
    ReadingFinishDate DATETIME,
    
    FOREIGN KEY (UsersID) REFERENCES Users(UsersID),
    FOREIGN KEY (BookID) REFERENCES Book(BookID),
    
    -- Bir user bir kitabı sadece 1 kez ekleyebilir
    UNIQUE (UsersID, BookID)
);
```

**Bu Projede Kullanımı:**
```python
# /start-reading - Okumaya başla
cursor.execute("""
    INSERT INTO dbo.UsersBook (UsersID, BookID, ReadStatus, StartDateS)
    VALUES (?, ?, 'okuyorum', GETDATE())
    ON CONFLICT (UsersID, BookID)  -- Zaten varsa update et
    DO UPDATE SET ReadStatus = 'okuyorum', StartDateS = GETDATE()
""", (user_id, book_id))

# /complete-book - Okumayı bitir
cursor.execute("""
    UPDATE dbo.UsersBook
    SET ReadStatus = 'okundu', Score = ?, ReviewText = ?, ReadingFinishDate = GETDATE()
    WHERE UsersID = ? AND BookID = ?
""", (rating, comment, user_id, book_id))
```

---

## 4. SQL SORGULARI - CRUD OPERASYONLARI

CRUD = Create, Read, Update, Delete (Oluştur, Oku, Güncelle, Sil)

### 4.1 CREATE (INSERT) - Veri Ekleme

```sql
-- Kullanıcı girişinde yeni user ekle
INSERT INTO Users (UserMail, PasswordHash, FirstName, CreateDate)
VALUES ('user@example.com', 'hashed_password', 'Ahmet', GETDATE());

-- Kitabı okumaya başla
INSERT INTO UsersBook (UsersID, BookID, ReadStatus, StartDateS)
VALUES (1, 5, 'okuyorum', GETDATE());

-- Yorum yap
INSERT INTO BookComment (BookID, UsersID, CommentText, CommentScore, CreateDate)
VALUES (5, 1, 'Harika bir kitap!', 9.5, GETDATE());
```

**Bu Projede INSERT Operasyonları:**

1. **Sign-up (Kayıt):**
   ```python
   # auth.py
   cursor.execute("""
       INSERT INTO vw_UserSignUp (UserMail, PasswordHash, FirstName)
       VALUES (?, ?, ?)
   """, (email, password_hash, first_name))
   conn.commit()
   ```

2. **Start Reading (Okumaya Başla):**
   ```python
   # views.py - start_reading()
   cursor.execute("""
       INSERT INTO dbo.UsersBook (UsersID, BookID, ReadStatus, StartDateS)
       VALUES (?, ?, 'okuyorum', GETDATE())
   """, (user_id, book_id))
   ```

3. **Complete Book (Bitir) - İf yoksa INSERT:**
   ```python
   cursor.execute(
       "EXEC usp_SaveFinishedBook @UsersID = ?, @BookID = ?, @Score = ?, @FinishDate = ?, @Comment = ?",
       (user_id, book_id, rating_val, now, comment)
   )
   # Stored procedure içerisinde:
   # IF NOT EXISTS(UsersBook satırı)
   #    INSERT...
   # ELSE
   #    UPDATE...
   ```

### 4.2 READ (SELECT) - Veri Okuma

```sql
-- Tüm kitapları oku
SELECT * FROM Book;

-- Belirli bir kitabı filtrele
SELECT * FROM Book WHERE BookID = 5;

-- Yorum açıklamasıyla oku
SELECT b.BookName, bc.CommentText, u.UserMail
FROM Book b
JOIN BookComment bc ON b.BookID = bc.BookID
JOIN Users u ON bc.UsersID = u.UsersID;

-- Ortalama puanı hesaplayarak oku
SELECT 
    b.BookID, 
    b.BookName, 
    AVG(ub.Score) AS AverageScore,
    COUNT(bc.CommentID) AS CommentCount
FROM Book b
LEFT JOIN UsersBook ub ON b.BookID = ub.BookID
LEFT JOIN BookComment bc ON b.BookID = bc.BookID
GROUP BY b.BookID, b.BookName;
```

**Bu Projede SELECT Operasyonları:**

1. **Anasayfa - Beğenilen Kitaplar:**
   ```python
   cursor.execute("""
       SELECT BookID, BookName, BookAuthor, BookImagePath, AverageScore, CommentCount
       FROM dbo.vw_AllBooks
       WHERE AverageScore >= 7
       ORDER BY AverageScore DESC, BookID DESC
   """)
   ```

2. **Arama Fonksiyonu:**
   ```python
   cursor.execute("""
       SELECT BookID, BookName, BookAuthor, BookImagePath, AverageScore
       FROM dbo.vw_AllBooks
       WHERE BookName LIKE ? OR BookAuthor LIKE ?
   """, (f'%{search_term}%', f'%{search_term}%'))
   ```

3. **Kullanıcının Kitapları:**
   ```python
   cursor.execute("""
       SELECT BookID, BookName, BookAuthor, ReadStatus, Score
       FROM dbo.vw_UserReadingBooks_Slim
       WHERE UsersID = ?
       ORDER BY StartDateS DESC
   """, (user_id,))
   ```

4. **Okunan Kitaplar:**
   ```python
   cursor.execute("""
       SELECT * FROM dbo.vw_UserReadingBooks_Slim
       WHERE UsersID = ? AND ReadStatus = 'okundu'
       ORDER BY ReadingFinishDate DESC
   """, (user_id,))
   ```

### 4.3 UPDATE (Güncelleme)

```sql
-- Okumayı başla
UPDATE UsersBook
SET ReadStatus = 'okuyorum', StartDateS = GETDATE()
WHERE UsersID = 1 AND BookID = 5;

-- Okumayı bitir, puan ve yorum ekle
UPDATE UsersBook
SET ReadStatus = 'okundu', 
    Score = 8.5, 
    ReviewText = 'Müthiş bir kitap!',
    ReadingFinishDate = GETDATE()
WHERE UsersID = 1 AND BookID = 5;

-- Şifreyi değiştir
UPDATE Users
SET PasswordHash = 'new_hashed_password'
WHERE UsersID = 1;
```

**Bu Projede UPDATE Operasyonları:**

```python
# views.py - start_reading()
# Eğer user zaten bu kitabı okumaya başlamışsa update et
cursor.execute("""
    UPDATE dbo.UsersBook 
    SET ReadStatus = 'okuyorum', StartDateS = GETDATE()
    WHERE UsersID = ? AND BookID = ?
""", (user_id, book_id))
```

### 4.4 DELETE (Silme)

```sql
-- Kullanıcının bir kitabı okuma listesinden çıkar
DELETE FROM UsersBook
WHERE UsersID = 1 AND BookID = 5;

-- Bir kitapla ilgili tüm yorumları sil (CASCADE)
DELETE FROM BookComment
WHERE BookID = 5;

-- Kitabı tamamen sil (cascade ile UsersBook ve BookComment de silinir)
DELETE FROM Book
WHERE BookID = 5;
```

**Bu Projede DELETE Operasyonları:**

```python
# views.py - remove_from_reading()
cursor.execute("""
    DELETE FROM dbo.UsersBook
    WHERE UsersID = ? AND BookID = ?
""", (user_id, book_id))
```

---

## 5. VIEWS (GÖRÜNÜMLER) - Sanal Tablolar

**View**, bir SELECT sorgusunun sonucunu sanal bir tablo olarak kaydeder. Her çağrıldığında sorgular çalışır (refreshed).

### 5.1 View Nedir?

```sql
-- Fiziki tablo ✅
CREATE TABLE Book (BookID, BookName, Author, ...);  
-- Gerçekten veri tutar, depolama gerektirir

-- Görünüm ❌
CREATE VIEW vw_AllBooks AS
SELECT 
    b.BookID, 
    b.BookName, 
    b.BookAuthor,
    AVG(ub.Score) AS AverageScore,
    COUNT(bc.CommentID) AS CommentCount
FROM Book b
LEFT JOIN UsersBook ub ON b.BookID = ub.BookID
LEFT JOIN BookComment bc ON b.BookID = bc.BookID
GROUP BY b.BookID, b.BookName, b.BookAuthor;

-- View'den seç (Select'te normal tablo gibi davranır)
SELECT * FROM vw_AllBooks WHERE AverageScore >= 7;
```

### 5.2 Bu Projede Kullanılan View'lar

#### **View 1: vw_AllBooks**
```sql
CREATE VIEW vw_AllBooks AS
SELECT 
    b.BookID,
    b.BookName,
    b.BookAuthor,
    b.BookImagePath,
    ISNULL(AVG(CAST(ub.Score AS FLOAT)), 0) AS AverageScore,
    COUNT(DISTINCT bc.CommentID) AS CommentCount
FROM Book b
LEFT JOIN UsersBook ub ON b.BookID = ub.BookID
LEFT JOIN BookComment bc ON b.BookID = bc.BookID
GROUP BY b.BookID, b.BookName, b.BookAuthor, b.BookImagePath;

-- Ne işe yarar?
-- - Kitapları, ortalama puanlarını, yorum sayısını bir sorguda gösterir
-- - Anasayfa, arama, tüm kitaplar sayfalarında kullanılır
-- - Her çağrıldığında yeniden hesapla (güncel veri)
```

**Python'da Kullanımı:**
```python
@views.route('/home')
def home():
    cursor.execute("""
        SELECT BookID, BookName, BookAuthor, BookImagePath, AverageScore, CommentCount
        FROM dbo.vw_AllBooks
        WHERE AverageScore >= 7
        ORDER BY AverageScore DESC
    """)
    popular_books = cursor.fetchall()
    return render_template('home.html', books=popular_books)
```

#### **View 2: vw_UserLogin**
```sql
CREATE VIEW vw_UserLogin AS
SELECT 
    u.UsersID,
    u.UserMail,
    u.PasswordHash
FROM Users u
WHERE u.UserMail IS NOT NULL;

-- Ne işe yarar?
-- - Login işleminde kullanıcı kontrolü yapar
-- - Sadece gerekli alanları döndürür (güvenlik)
```

**Python'da Kullanımı:**
```python
@auth.route('/login', methods=['POST'])
def login():
    email = request.form.get('email')
    cursor.execute("""
        SELECT UsersID, UserMail, PasswordHash 
        FROM vw_UserLogin 
        WHERE UserMail = ?
    """, (email,))
    row = cursor.fetchone()
    if row:
        uid, user_email, password_hash = row
        if check_password_hash(password_hash, password):
            # Başarılı giriş
```

#### **View 3: vw_UserReadingBooks_Slim**
```sql
CREATE VIEW vw_UserReadingBooks_Slim AS
SELECT 
    ub.UsersBook_ID,
    ub.UsersID,
    b.BookID,
    b.BookName,
    b.BookAuthor,
    b.BookImagePath,
    ub.ReadStatus,  -- 'okunacak', 'okuyorum', 'okundu'
    ub.Score,
    ub.ReviewText,
    ub.StartDateS,
    ub.ReadingFinishDate
FROM UsersBook ub
JOIN Book b ON ub.BookID = b.BookID
WHERE ub.UsersID IS NOT NULL;

-- Ne işe yarar?
-- - Kullanıcının kütüphanesini gösterir
-- - Okumakta olan, okuyacak, okunan kitapları filtreler
```

**Python'da Kullanımı:**
```python
@views.route('/my-books')
def my_books():
    cursor.execute("""
        SELECT BookID, BookName, BookAuthor, ReadStatus, Score
        FROM dbo.vw_UserReadingBooks_Slim
        WHERE UsersID = ?
        ORDER BY StartDateS DESC
    """, (user_id,))
    
    # ReadStatus'e göre grupla
    reading_books = [b for b in books if b.ReadStatus == 'okuyorum']
    toread_books = [b for b in books if b.ReadStatus == 'okunacak']
    read_books = [b for b in books if b.ReadStatus == 'okundu']
```

### 5.3 View Avantajları

| Avantaj | Açıklama |
|---------|----------|
| **Basitleştirme** | Karmaşık JOIN sorguları gizle |
| **Güvenlik** | Hassas sütunları sakla (örn: PasswordHash) |
| **Yeniden Kullanım** | Aynı view birçok yerde kullan |
| **Performans** | Pre-computed aggregations (eğer indexed) |
| **Maintenance** | Sorgu değişirse, tüm uygulamada güncellenir |

---

## 6. STORED PROCEDURES (SAKLANAN YORDAMLAR)

**Stored Procedure**, SQL Server'da kaydedilmiş bir SQL programıdır. Python'dan çağrılır, işleme tamamlanır ve sonuç döner.

### 6.1 Stored Procedure Nedir?

```sql
-- Normal SQL (Client'tan her çalıştırılır):
UPDATE UsersBook 
SET ReadStatus = 'okundu', Score = 8.5, ReviewText = 'Güzel!'
WHERE UsersID = 1 AND BookID = 5;

-- Stored Procedure (Bir kere yazılır, tekrar çalıştırılır):
CREATE PROCEDURE usp_SaveFinishedBook
    @UsersID INT,
    @BookID INT,
    @Score FLOAT,
    @FinishDate DATETIME,
    @Comment NVARCHAR(MAX)
AS
BEGIN
    -- Lojik burada (Client'ta değil)
    IF NOT EXISTS (SELECT 1 FROM UsersBook WHERE UsersID = @UsersID AND BookID = @BookID)
    BEGIN
        INSERT INTO UsersBook (UsersID, BookID, ReadStatus, Score, ReviewText, ReadingFinishDate, ReadingStartDate)
        VALUES (@UsersID, @BookID, 'okundu', @Score, @Comment, @FinishDate, GETDATE());
    END
    ELSE
    BEGIN
        UPDATE UsersBook 
        SET ReadStatus = 'okundu', Score = @Score, ReviewText = @Comment, ReadingFinishDate = @FinishDate
        WHERE UsersID = @UsersID AND BookID = @BookID;
    END
    
    -- Trigger otomatik CommentCount güncelleyecek
END;
```

### 6.2 Bu Projede Kullanılan Procedure

#### **Procedure: usp_SaveFinishedBook**

**Python'da Çağrılması:**
```python
@views.route('/complete-book', methods=['POST'])
def complete_book():
    book_id = int(form.get('book_id'))
    rating_val = float(form.get('rating'))
    comment = form.get('comment') or ''
    user_id = int(current_user.id)
    now = datetime.now()
    
    # Procedure çağırma
    cursor.execute(
        "EXEC usp_SaveFinishedBook @UsersID = ?, @BookID = ?, @Score = ?, @FinishDate = ?, @Comment = ?",
        (user_id, book_id, rating_val, now, comment if comment.strip() else None)
    )
    conn.commit()
```

**Procedure'ün Faydaları:**

| Fayda | Açıklama |
|-------|----------|
| **Lojik Merkezi** | İş mantığı SQL Server'da tutulur |
| **Güvenlik** | Parameterized (SQL Injection koruması) |
| **Performans** | Önceden derlenmiş, hızlı çalışır |
| **Transaction** | BEGIN...END içinde atomik işlem |
| **Trigger İntegrasyonu** | Otomatik CommentCount güncellemesi |

---

## 7. TRIGGERS (TETIKLEYICILER)

**Trigger**, bir olay (INSERT, UPDATE, DELETE) gerçekleştiğinde otomatik olarak çalışan SQL kodu.

### 7.1 Trigger Nedir?

```sql
-- PROBLEM: Her yorum eklendiğinde CommentCount'u manuel güncellemek zor

-- ÇÖZÜM: Trigger
CREATE TRIGGER trg_UpdateCommentCount_Insert
ON BookComment
AFTER INSERT
AS
BEGIN
    -- Yorum eklendiğinde
    UPDATE Book
    SET CommentCount = (SELECT COUNT(*) FROM BookComment WHERE BookID = Book.BookID)
    WHERE BookID IN (SELECT BookID FROM inserted);
END;

-- Artık:
INSERT INTO BookComment VALUES (BookID=5, Comment='Güzel!');
-- ↓
-- Trigger otomatik çalışır
-- ↓
-- UPDATE Book SET CommentCount = 45 WHERE BookID = 5;
```

### 7.2 Bu Projede Trigger'lar

#### **Trigger 1: CommentCount Güncellemesi**

```sql
CREATE TRIGGER trg_UpdateCommentCount_Insert
ON BookComment
AFTER INSERT
AS
BEGIN
    UPDATE Book
    SET CommentCount = (
        SELECT COUNT(*) FROM BookComment WHERE BookID = inserted.BookID
    )
    WHERE BookID IN (SELECT BookID FROM inserted);
END;

CREATE TRIGGER trg_UpdateCommentCount_Delete
ON BookComment
AFTER DELETE
AS
BEGIN
    UPDATE Book
    SET CommentCount = (
        SELECT COUNT(*) FROM BookComment WHERE BookID = deleted.BookID
    )
    WHERE BookID IN (SELECT BookID FROM deleted);
END;
```

**Python'da Otomatik Tetikleme:**
```python
# Yorum ekleme (Trigger otomatik çalışacak)
cursor.execute("""
    INSERT INTO BookComment (BookID, UsersID, CommentText, CommentScore, CreateDate)
    VALUES (?, ?, ?, ?, GETDATE())
""", (book_id, user_id, comment, score))

# CommentCount SQL Server tarafından otomatik güncellenmiş!
```

#### **Trigger 2: AverageScore Güncellemesi**

```sql
CREATE TRIGGER trg_UpdateAverageScore_Insert
ON UsersBook
AFTER INSERT, UPDATE
AS
BEGIN
    UPDATE Book
    SET AverageScore = (
        SELECT AVG(CAST(Score AS FLOAT)) FROM UsersBook 
        WHERE BookID = Book.BookID AND Score IS NOT NULL
    )
    WHERE BookID IN (SELECT BookID FROM inserted);
END;
```

**Avantajları:**

| Avantaj | Açıklama |
|---------|----------|
| **Otomatik** | Manuel UPDATE'e gerek yok |
| **Güvenilir** | Tetikleme her zaman çalışır |
| **Performans** | vw_AllBooks'te her sorguda yeniden hesaplamaz (cached) |
| **Data Consistency** | CommentCount ve AverageScore her zaman güncel |

---

## 8. TRANSACTIONS (İŞLEMLER)

**Transaction**, bir veya birden fazla SQL komutunun atomik (bölünmez) bir birim olarak çalışmasıdır.

### 8.1 Transaction Nedir?

```sql
-- PROBLEM: Bazı şeyler yarım kalırsa?
BEGIN TRANSACTION
    DELETE FROM UsersBook WHERE UsersID = 1, BookID = 5;  -- Silindi
    -- ❌ Sunucu çöktü!
    DELETE FROM BookComment WHERE BookID = 5;             -- Bu çalışmadı!
END TRANSACTION

-- ÇÖZÜM: ROLLBACK
BEGIN TRANSACTION
    DELETE FROM UsersBook WHERE UsersID = 1;
    DELETE FROM BookComment WHERE BookID = 5;
    
    IF @@ERROR <> 0  -- Hata varsa
        ROLLBACK;     -- Her şeyi geri al (undo)
    ELSE
        COMMIT;       -- Hepsini kaydet
END TRANSACTION
```

### 8.2 Bu Projede Transactions

```python
# views.py - complete_book()
conn = None
try:
    conn = open_connection()
    cursor = conn.cursor()
    
    # Procedure çağırma (İçerde BEGIN...COMMIT vardır)
    cursor.execute(
        "EXEC usp_SaveFinishedBook @UsersID = ?, @BookID = ?, @Score = ?, @FinishDate = ?, @Comment = ?",
        (user_id, book_id, rating_val, now, comment)
    )
    conn.commit()  # ✅ İşlemi kaydet
    
    flash('Kitap başarıyla okundu olarak kaydedildi.', 'success')
    return redirect(url_for('views.category_read'))
    
except Exception as e:
    print(f"[ERROR] {e}")
    if conn:
        conn.rollback()  # ❌ Hata varsa geri al
    flash('Kaydetme sırasında bir hata oluştu.', 'error')
    return render_template(...)
finally:
    if conn:
        conn.close()
```

**ACID Özelliği:**

| Özellik | Açıklama | Bu Projede |
|---------|----------|-----------|
| **Atomicity** | Tümü yada hiçbiri | Complete_book procedure'ü |
| **Consistency** | Veri tutarlılığı | Foreign Key, CHECK constraints |
| **Isolation** | İzolasyon | SQL Server tarafından |
| **Durability** | Kalıcılık | Disk'e yazıldıktan sonra |

---

## 9. İNDEXLEME (Indexing)

**Index**, veritabanında hızlı sorgu yapmayı sağlayan bir veri yapısıdır (kitabın dizinine benzer).

### 9.1 Index Nedir?

```sql
-- INDEX OLMADAN:
SELECT * FROM Book WHERE BookName = 'Kar';
-- → Tüm 100.000 satırı tarat (LINEAR SCAN) 😞

-- INDEX İLE:
CREATE INDEX idx_Book_BookName ON Book(BookName);
SELECT * FROM Book WHERE BookName = 'Kar';
-- → B-Tree'de arama, 20-30 satır okuma (FAST) 😊
```

### 9.2 Bu Projede Gereken İndexler

```sql
-- PRIMARY KEY (Otomatik index)
ALTER TABLE Book
ADD PRIMARY KEY (BookID);

ALTER TABLE UsersBook
ADD PRIMARY KEY (UsersBook_ID);

-- FOREIGN KEY İndexler
CREATE INDEX idx_UsersBook_UsersID ON UsersBook(UsersID);
CREATE INDEX idx_UsersBook_BookID ON UsersBook(BookID);
CREATE INDEX idx_BookComment_BookID ON BookComment(BookID);
CREATE INDEX idx_BookComment_UsersID ON BookComment(UsersID);

-- SEARCH İNDEXLERİ
CREATE INDEX idx_Book_BookName ON Book(BookName);
CREATE INDEX idx_Book_BookAuthor ON Book(BookAuthor);
CREATE INDEX idx_Users_UserMail ON Users(UserMail);

-- COMPOSITE İNDEX (İki sütun beraber)
CREATE INDEX idx_UsersBook_User_Book ON UsersBook(UsersID, BookID);
```

**Bu Projede Kullanılan Sorgular:**

```python
# 1. Arama (BookName ve BookAuthor)
cursor.execute("""
    SELECT * FROM vw_AllBooks
    WHERE BookName LIKE ? OR BookAuthor LIKE ?
""")
-- İndex: idx_Book_BookName, idx_Book_BookAuthor

# 2. Login (Email araması)
cursor.execute("""
    SELECT * FROM vw_UserLogin WHERE UserMail = ?
""")
-- İndex: idx_Users_UserMail

# 3. Kullanıcının Kitapları
cursor.execute("""
    SELECT * FROM vw_UserReadingBooks_Slim WHERE UsersID = ?
""")
-- İndex: idx_UsersBook_UsersID
```

---

## 10. QUERY OPTİMİZASYONU VE PERFORMANS

### 10.1 N+1 Problem (Bu Projede VAR!)

```python
# ❌ YANLIŞ (N+1 Problem):
books = cursor.execute("SELECT * FROM Book").fetchall()
for book in books:  # Her kitap için
    cursor.execute("SELECT COUNT(*) FROM BookComment WHERE BookID = ?", (book['BookID'],))
    # → N sorgu!

# ✅ DOĞRU (Tek Sorgu):
cursor.execute("""
    SELECT b.*, COUNT(bc.CommentID) AS CommentCount
    FROM Book b
    LEFT JOIN BookComment bc ON b.BookID = bc.BookID
    GROUP BY b.BookID
""")
# → 1 sorgu!
```

**Bu Projede Çözüm:**
```python
# vw_AllBooks VIEW'ı kullanarak tek sorguda tümü:
cursor.execute("""
    SELECT BookID, BookName, BookAuthor, AverageScore, CommentCount
    FROM dbo.vw_AllBooks  -- Zaten hesaplanmış
""")
```

### 10.2 SELECT * PROBLEMI

```python
# ❌ YANLIŞ
cursor.execute("SELECT * FROM Book")  -- Tüm sütunlar (100 MB!)

# ✅ DOĞRU
cursor.execute("SELECT BookID, BookName, BookAuthor FROM Book")  -- Sadece gerekli (1 MB)
```

**Bu Projede Doğru Kullanım:**
```python
@views.route('/home')
def home():
    cursor.execute("""
        SELECT BookID, BookName, BookAuthor, BookImagePath, AverageScore, CommentCount
        FROM dbo.vw_AllBooks
        WHERE AverageScore >= 7
    """)
    # Gereksiz sütunlar seçilmiyor ✅
```

---

## 11. ENCODING VE KARAKTER DESTEĞİ

Bu proje **Türkçe karakterler** için özel çalışmalar yaptı:

### 11.1 Veritabanı Seviyesi

```python
# database.py
conn_string = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    f"SERVER={server};"
    f"DATABASE={database};"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)
conn = pyodbc.connect(conn_string)
conn.setencoding(encoding='utf-8')  # ✅ UTF-8 Encoding
```

### 11.2 Flask Seviyesi

```python
# __init__.py
app.config['JSON_AS_ASCII'] = False  # ✅ JSON'da Türkçe karakterler

@app.after_request
def set_charset(response):
    if 'Content-Type' in response.headers:
        response.headers['Content-Type'] += '; charset=UTF-8'
    return response
```

### 11.3 SQL Seviyesi

```sql
-- Tabloları UTF-8 ile oluştur
CREATE TABLE Book (
    BookID INT PRIMARY KEY,
    BookName NVARCHAR(255),  -- ← Unicode (Türkçe destekler)
    BookAuthor NVARCHAR(255),
    ReviewText NVARCHAR(MAX)
);
```

---

## ÖZET - Proje Mimarisinin DBMS Bileşenleri

```
┌──────────────────────────────────────────────────────┐
│              Flask Web Application                   │
│  (main.py → website/__init__.py → views.py)         │
└────────────────────────┬─────────────────────────────┘
                         │
                    [PyODBC]
                         │
┌────────────────────────┴─────────────────────────────┐
│           SQL Server - BookReviewDB                  │
├──────────────────────────────────────────────────────┤
│ TABLES:                   VIEWS:                     │
│ ├─ Users                  ├─ vw_AllBooks            │
│ ├─ Book                   ├─ vw_UserLogin           │
│ ├─ UsersBook (M:M Join)   └─ vw_UserReadingBooks    │
│ ├─ BookComment (1:M)                                │
│ └─ BookFavorites (1:M)    STORED PROCEDURES:        │
│                           └─ usp_SaveFinishedBook   │
│ INDEXES:                                            │
│ ├─ PK_Book                TRIGGERS:                 │
│ ├─ idx_Users_UserMail     ├─ trg_UpdateCommentCount│
│ ├─ idx_Book_BookName      └─ trg_UpdateAverageScore
│ └─ idx_UsersBook_UsersID                           │
│                                                     │
│ CONSTRAINTS:              RELATIONSHIPS:           │
│ ├─ Primary Keys           ├─ 1:M (Book-Comment)   │
│ ├─ Foreign Keys           ├─ M:M (Users-Book)     │
│ ├─ Check Constraints      └─ 1:M (Users-Comment) │
│ └─ Unique Constraints                             │
│                                                     │
│ ENCODING: UTF-8 (Türkçe karakterler)               │
└──────────────────────────────────────────────────────┘
```

---

## SONUÇ

Bu proje, **Veritabanı Yönetim Sistemi dersi**nin tüm temel konseptlerini kullanmıştır:

✅ **Tasarım:** Normalizasyon (3NF), ER Modeli, İlişkiler  
✅ **Veri Bütünlüğü:** Entity, Referanssal, Domain Integrity  
✅ **SQL:** CRUD, Views, Stored Procedures, Triggers, Transactions  
✅ **Performans:** Indexing, Query Optimization  
✅ **Güvenlik:** Parameterized Queries, Password Hashing  
✅ **Uluslararası:** UTF-8 Encoding (Türkçe karakterler)

Bu yapı, gerçek bir **Production veritabanı sistemi** için gerekli tüm bileşenleri içerir.
