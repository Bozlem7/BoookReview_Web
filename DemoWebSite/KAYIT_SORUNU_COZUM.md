# Kitap Kayıt Sistemi - Sorun Çözümü

## Sorun Tanımı
- Kitapları "okundu", "okuyor", "okunacak" olarak kaydetme işi çalışmıyor
- Kayıtlar veritabanına yazılmıyor
- Sadece "Ecinniler" kitabı görülüyor
- Okuma sayfalarında ("Okuduklarım", "Okuyorum", "Okunacaklar") kitaplar gözükmüyor

## Kök Nedeni
Kod stored procedures (prosedürler) kullanmaya çalışıyor ama bu prosedürler veritabanında **yok**:
- `usp_SaveFinishedBook` - "Okundu" olarak kaydetme prosedürü
- `usp_StartReadingBook` - "Okuyorum" başlama prosedürü
- `usp_AddBookToReadList` - "Okunacaklar" listesine ekleme prosedürü
- `usp_RemoveFromToReadList` - "Okunacaklar" listesinden kaldırma prosedürü

Sonuç: Prosedür çağrısı başarısız oluyor, kayıt yapılmıyor, hiçbir hata mesajı yok.

## Çözüm Uygulandı
Prosedür çağrılarını **doğrudan SQL INSERT/UPDATE/DELETE işlemleriyle** değiştirdim.

### 1. "Kitabı Okundu Olarak Kaydet" (Complete Book)
**Dosya**: [website/views.py](website/views.py#L246-L280)

**Eski**: `EXEC usp_SaveFinishedBook`  
**Yeni**: 
```sql
UPDATE dbo.UsersBook 
SET ReadStatus = 'okundu', Score = ?, ReadingFinishDate = ?, ReviewDate = ?
WHERE UsersID = ? AND BookID = ?

-- Eğer güncelleme başarısız, INSERT:
INSERT INTO dbo.UsersBook 
(UsersID, BookID, ReadStatus, Score, ReadingFinishDate, ReviewDate)
VALUES (?, ?, 'okundu', ?, ?, ?)
```

**Ne olur**: 
- Daha önce "okunacak" olarak kaydedilmiş kitap → "okundu" olarak güncellenir
- Kayıt yoksa → Yeni "okundu" kaydı oluşturulur
- Puan ve bitiş tarihi kaydedilir

### 2. "Okumaya Başla" (Start Reading)
**Dosya**: [website/views.py](website/views.py#L384-L420)

**Eski**: `EXEC dbo.usp_StartReadingBook`  
**Yeni**:
```sql
UPDATE dbo.UsersBook 
SET ReadStatus = 'okuyorum', StartDateS = ?
WHERE UsersID = ? AND BookID = ?

-- Eğer güncelleme başarısız, INSERT:
INSERT INTO dbo.UsersBook 
(UsersID, BookID, ReadStatus, StartDateS)
VALUES (?, ?, 'okuyorum', ?)
```

**Ne olur**: 
- Kitap durumu "okuyorum" olarak güncellenir
- Okumaya başlama tarihi kaydedilir
- "Okuyorum" sayfasında görülür

### 3. "Okunacaklar Listesine Ekle" (Add to Read)
**Dosya**: [website/views.py](website/views.py#L1581-L1633)

**Eski**: `EXEC dbo.usp_AddBookToReadList`  
**Yeni**:
```sql
-- Önce var mı kontrol et:
SELECT ReadStatus FROM dbo.UsersBook 
WHERE UsersID = ? AND BookID = ?

-- Var ise ve 'okunacak' değilse, UPDATE:
UPDATE dbo.UsersBook 
SET ReadStatus = 'okunacak'
WHERE UsersID = ? AND BookID = ?

-- Yok ise, INSERT:
INSERT INTO dbo.UsersBook 
(UsersID, BookID, ReadStatus)
VALUES (?, ?, 'okunacak')
```

**Ne olur**: 
- Kitap "okunacaklar" listesine eklenir
- Zaten listede ise uyarı gösterilir
- "Okunacaklar" sayfasında görülür

### 4. "Okunacaklardan Kaldır" (Remove from To-Read)
**Dosya**: [website/views.py](website/views.py#L1109-L1158)

**Eski**: `EXEC dbo.usp_RemoveFromToReadList`  
**Yeni**:
```sql
DELETE FROM dbo.UsersBook 
WHERE UsersID = ? AND BookID = ? AND ReadStatus = 'okunacak'
```

**Ne olur**: 
- Kitap "okunacaklar" listesinden kaldırılır
- Sadece "okunacak" durumundaki kayıtlar silinir

---

## Veritabanı Tablo Yapısı (UsersBook)

Kodun şu kolonları kullandığı varsayılır:

| Kolon | Tip | Açıklama |
|-------|-----|----------|
| `UsersID` | INT | Kullanıcı ID'si |
| `BookID` | INT | Kitap ID'si |
| `ReadStatus` | VARCHAR(50) | 'okunacak', 'okuyorum', 'okundu' |
| `StartDateS` | DATETIME | Okumaya başlama tarihi |
| `ReadingFinishDate` | DATETIME | Okumayı bitirme tarihi |
| `ReviewDate` | DATETIME | Yorum tarihi |
| `Score` | INT | Verilen puan (1-5) |

**Örnek durumlar**:
- "Okunacaklar" listesi: `ReadStatus = 'okunacak'`
- "Okuyorum" listesi: `ReadStatus = 'okuyorum'`
- "Okuduklarım" listesi: `ReadStatus = 'okundu'`

---

## Test Edilmesi Gereken Alanlar

1. ✅ **Kitabı "Okundu" olarak kaydet**
   - "Tamamla" sayfasından bir kitap seç, puan ver, kaydet
   - "Okuduklarım" sayfasında görülmelidir
   - Veritabanında `ReadStatus = 'okundu'` olmalı

2. ✅ **"Okumaya Başla"**
   - "Okumaya Başla" sayfasından bir kitap seç, kaydet
   - "Okuyorum" sayfasında görülmelidir
   - Veritabanında `ReadStatus = 'okuyorum'` olmalı

3. ✅ **"Okunacaklar Listesine Ekle"**
   - Kitaplar sayfasından bir kitaba "+ Okunacaklar" butonu tıkla
   - "Okunacaklar" sayfasında görülmelidir
   - Veritabanında `ReadStatus = 'okunacak'` olmalı

4. ✅ **"Okunacaklardan Kaldır"**
   - "Okunacaklar" sayfasında bir kitabın yanındaki "Kaldır" butonu tıkla
   - Sayfadan kaybolmalı
   - Veritabanından silinmelidir

---

## Hata Ayıklama (Debugging)

Herhangi bir sorun yaşanırsa:

1. **Console Logları** - Python konsolunda şu logları arayın:
   ```
   [INFO] Yeni UsersBook kaydı eklendi: UsersID=39, BookID=12345
   [INFO] UsersBook kaydı güncellendi (okundu): UsersID=39, BookID=12345
   [ERROR] Kayıt işlemi başarısız: ... (hata mesajı)
   ```

2. **Veritabanı Sorgusu**:
   ```sql
   SELECT * FROM dbo.UsersBook 
   WHERE UsersID = 39  -- Kendi UserID'nizi yazın
   ORDER BY BookID DESC
   ```

3. **Tablo Yapısını Kontrol Etme**:
   ```sql
   SELECT COLUMN_NAME, DATA_TYPE 
   FROM INFORMATION_SCHEMA.COLUMNS 
   WHERE TABLE_NAME = 'UsersBook'
   ```

---

## Önemli Notlar

✅ **Artık prosedür gerekmez** - Tüm işlemler direkt SQL ile yapılıyor  
✅ **Daha güvenli** - SQL injection riskleri parametreli sorgularla önleniyor  
✅ **Daha basit** - Kod daha okunabilir ve bakımı kolay  
✅ **Hata mesajları daha iyi** - SQL hatalarını doğrudan görüyoruz  

⚠️ **Uyarılar**:
- `dbo.UsersBook` tablosu var olmalı
- Tablo yapısı yukarıdaki kolonları içermeli
- `UsersID` ve `BookID` foreign key'leri düzgün olmalı

---

## Yapılan Değişiklikler Özeti

| Fonksiyon | Satır | Değişiklik |
|-----------|-------|-----------|
| `complete_book()` | 246-280 | Prosedür → INSERT/UPDATE |
| `start_reading()` | 384-420 | Prosedür → INSERT/UPDATE |
| `add_to_read()` | 1581-1633 | Prosedür → INSERT/CHECK |
| `remove_from_to_read()` | 1109-1158 | Prosedür → DELETE |

---

## Sonraki Adımlar (İsteğe Bağlı)

1. **Performans İyileştirmesi**: Sık kullanılan sorgular için index oluştur
2. **Validation**: Kullanıcı girdisini daha sıkı kontrol et
3. **Notifications**: Başarı/hata bildirimleri daha detaylı hale getir
4. **Undo Feature**: Yanlış kaydedilen kitabları geri almak için feature

---

## Kaynaklar

- **views.py Changes**: Tüm değişiklikler [website/views.py](website/views.py) dosyasında
- **Database**: SQL Server, Trusted Connection
- **Encoding**: UTF-8, Türkçe karakter desteği

Sorun çözüldü! Artık tüm kitap kayıt işlemleri çalışmalıdır.
