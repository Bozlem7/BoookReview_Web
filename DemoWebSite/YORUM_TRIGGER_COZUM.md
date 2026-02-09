# Yorum ve Trigger Sorunu - Çözüm

## Problem
Yorum ekledikten sonra:
- Trigger tetiklenmiyor
- CommentCount güncellenmiyor
- Değişiklikler gözükmüyor

**Kök Neden**: Kod `usp_AddBookReview` ve diğer stored procedure'ları çağırmaya çalışıyor ama bu prosedürler **veritabanında yok**.

---

## Çözüm Uygulandı

### 1. Yorum Ekleme (book_details)
**Dosya**: [website/views.py](website/views.py#L1335-L1365)

**Eski**: `EXEC usp_AddBookReview ?, ?, ?, ?`
**Yeni**: Doğrudan SQL INSERT/UPDATE

```sql
-- Eğer daha önce yorum varsa:
UPDATE dbo.UsersBook 
SET ReviewText = ?, Score = ?, ReviewDate = ? 
WHERE UsersID = ? AND BookID = ?

-- Yok ise:
INSERT INTO dbo.UsersBook (UsersID, BookID, ReviewText, Score, ReviewDate, ReadStatus)
VALUES (?, ?, ?, ?, ?, 'okundu')

-- CommentCount güncelle:
UPDATE dbo.Book 
SET CommentCount = (SELECT COUNT(*) FROM dbo.UsersBook 
                     WHERE BookID = ? AND ReviewText IS NOT NULL)
WHERE BookID = ?
```

**Ne olur**:
- ✅ Yorum UsersBook tablosuna yazılır
- ✅ Score ve ReviewDate kaydedilir
- ✅ **CommentCount otomatik güncellenir**
- ✅ Kitap detaylı sayfasında yorum görülür

---

### 2. Kitap Tamamlama (complete_book)
**Dosya**: [website/views.py](website/views.py#L222-L250)

**Eski**: `EXEC usp_SaveFinishedBook ?, ?, ?, ?, ?`
**Yeni**: Doğrudan SQL UPDATE/INSERT

```sql
-- Eğer daha önce kayıt varsa:
UPDATE dbo.UsersBook 
SET ReadStatus = 'okundu', Score = ?, ReadingFinishDate = ?, ReviewDate = ? 
WHERE UsersID = ? AND BookID = ?

-- Yok ise:
INSERT INTO dbo.UsersBook (UsersID, BookID, ReadStatus, Score, ReadingFinishDate, ReviewDate)
VALUES (?, ?, 'okundu', ?, ?, ?)
```

**Ne olur**:
- ✅ Kitap "okundu" olarak işaretlenir
- ✅ Puan ve bitiş tarihi kaydedilir
- ✅ "Okuduklarım" sayfasında görülür

---

### 3. Okumaya Başlama (start_reading)
**Dosya**: [website/views.py](website/views.py#L357-L381)

**Eski**: `EXEC dbo.usp_StartReadingBook ?, ?, ?`
**Yeni**: Doğrudan SQL UPDATE/INSERT

```sql
-- Eğer daha önce kayıt varsa:
UPDATE dbo.UsersBook 
SET ReadStatus = 'okuyorum', StartDateS = ? 
WHERE UsersID = ? AND BookID = ?

-- Yok ise:
INSERT INTO dbo.UsersBook (UsersID, BookID, ReadStatus, StartDateS)
VALUES (?, ?, 'okuyorum', ?)
```

**Ne olur**:
- ✅ Kitap "okuyorum" olarak işaretlenir
- ✅ Başlama tarihi kaydedilir
- ✅ "Okuyorum" sayfasında görülür

---

## Trigger Mekanizması

Trigger artık **doğrudan views.py'de çalışıyor**:

```python
# CommentCount güncelleme
cursor.execute(
    """UPDATE dbo.Book 
       SET CommentCount = (SELECT COUNT(*) FROM dbo.UsersBook 
                           WHERE BookID = ? AND ReviewText IS NOT NULL)
       WHERE BookID = ?""",
    (book_id, book_id)
)
```

Bu sorgu her yorum eklendiğinde veya güncellendiğinde çalışarak `CommentCount`'u gerçek değere göre ayarlar.

---

## Veritabanı Tablosu Yapısı (UsersBook)

Kodun varsayıldığı sütunlar:

| Sütun | Tip | Açıklama |
|-------|-----|----------|
| `UsersID` | INT | Kullanıcı ID'si |
| `BookID` | INT | Kitap ID'si |
| `ReadStatus` | VARCHAR(50) | 'okunacak', 'okuyorum', 'okundu' |
| `StartDateS` | DATETIME | Okumaya başlama tarihi |
| `ReadingFinishDate` | DATETIME | Okumayı bitirme tarihi |
| `ReviewDate` | DATETIME | Yorum tarihi |
| `Score` | INT | Verilen puan (1-10) |
| `ReviewText` | VARCHAR(MAX) | Yorum metni |

---

## Test Adımları

### Test 1: Yorum Ekle
1. Bir kitap detaylarını aç
2. Yorum formu doldur (min 10 karakter)
3. Puan seç ve gönder
4. **Beklenen**: 
   - ✅ Başarı mesajı görülür
   - ✅ Yorum listede belirir
   - ✅ Kitap başlığında "Toplam Yorum" sayısı artar

### Test 2: CommentCount Güncellemesi
1. Kitap detaylarında yorum sayısı kaydedilir
2. Sayfayı yenile (F5)
3. **Beklenen**:
   - ✅ Yorum sayısı güncellenmiş kalır
   - ✅ Veritabanında `Book.CommentCount` artmıştır

### Test 3: Kitap Tamamla
1. /complete-book sayfasına git
2. Bir kitap seç, puan ver ve kaydet
3. /my-books/read sayfasına git
4. **Beklenen**:
   - ✅ Kitap "Okuduklarım" listesinde görülür
   - ✅ Puanı gözükür

### Test 4: Okumaya Başla
1. /start-reading sayfasına git
2. Bir kitap seç ve kaydet
3. /my-books/reading sayfasına git
4. **Beklenen**:
   - ✅ Kitap "Okuyorum" listesinde görülür

---

## Hata Ayıklama

Eğer işlemler çalışmıyorsa:

### Hata: "AttributeError" 
**Neden**: Veritabanında beklenen sütun yok
**Çözüm**: Tablo yapısını kontrol et
```sql
EXEC sp_help 'dbo.UsersBook'
EXEC sp_help 'dbo.Book'
```

### Hata: "Constraint" hatası
**Neden**: Foreign key ihlali
**Çözüm**: UsersID ve BookID'nin veritabanında var olduğundan emin ol

### Hata: Yorum eklendi ama görmüyorum
**Neden**: Sayfa cache'lenmiş
**Çözüm**: Ctrl+Shift+Delete (cache temizle) veya inkognito modda test et

---

## Başarı Göstergeleri

✅ Yorum eklendikten sonra:
- Anında sayfada görünür
- CommentCount artar
- Sayfayı yenileyince sayı korunur

✅ Kitap tamamlandığında:
- ReadStatus = 'okundu' olur
- "Okuduklarım" listesinde görülür
- Puan kaydedilir

✅ Okumaya başlandığında:
- ReadStatus = 'okuyorum' olur
- "Okuyorum" listesinde görülür
- Başlama tarihi kaydedilir

---

## Sorun Çözüldü! ✅

Artık tüm yorum işlemleri doğrudan SQL üzerinden çalışıyor ve CommentCount düzgün şekilde güncelleniyor.
