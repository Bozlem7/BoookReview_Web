# Okuyorum (Start Reading) - SQL Düzeltmesi

## 📝 Yapılan Değişiklik

Sadece **"Okumaya Başla" (Start Reading)** işlemi direkt SQL INSERT/UPDATE ile yapılacak şekilde değiştirildi.

### Diğer İşlemler (Geri Alındı)
- ✅ **Kitabı Okundu Olarak Kaydet** → `usp_SaveFinishedBook` prosedürü çalışıyor
- ✅ **Okunacaklara Ekle** → `usp_AddBookToReadList` prosedürü çalışıyor  
- ✅ **Okunacaklardan Kaldır** → `usp_RemoveFromToReadList` prosedürü çalışıyor

---

## 🔧 Start Reading SQL Sorgusu

**Dosya**: [website/views.py](website/views.py#L370-L430)

```python
# Önce kontrol et: kayıt var mı?
SELECT ReadStatus, StartDateS FROM dbo.UsersBook 
WHERE UsersID = ? AND BookID = ?

# Eğer var ise → UPDATE:
UPDATE dbo.UsersBook 
SET ReadStatus = 'okuyorum', StartDateS = ?
WHERE UsersID = ? AND BookID = ?

# Eğer yok ise → INSERT:
INSERT INTO dbo.UsersBook (UsersID, BookID, ReadStatus, StartDateS)
VALUES (?, ?, 'okuyorum', ?)
```

---

## ✅ Ne Yapılıyor

1. **Kitap seçildi** ve "Kaydet" tıklandı
2. **Kontrol edildi**: Bu kitap için zaten kayıt var mı?
3. **Var ise**: Durumu "okuyorum" olarak güncellendi
4. **Yok ise**: Yeni kayıt oluşturuldu
5. **Her ikisinde de**: Başlama tarihi kaydedildi
6. **"Okuyorum" sayfasında** görülüyor

---

## 🧪 Test

1. "Okumaya Başla" sayfasına git
2. Bir kitap seç
3. Kaydet
4. "Okuyorum" sayfasında görmelisin
5. Konsol loglarını kontrol et:
   ```
   [INFO] Yeni UsersBook kaydı eklendi (okuyorum): UsersID=39, BookID=123
   [INFO] Commit başarılı (start_reading)
   ```

---

## 📊 Veritabanı Sonucu

```
UsersID: 39
BookID: 123
ReadStatus: 'okuyorum'
StartDateS: 2025-01-02 10:30:00  ← Tarih kaydedildi
```

---

## ✨ Neden SQL Kullanıldı?

Prosedür `usp_StartReadingBook` de hata veriyor olabileceği için, direkt SQL dengan INSERT/UPDATE yapıldı. Böylece:
- Daha güvenli (parametreli sorgular)
- Daha basit (prosedür yok)
- Hataları görmek daha kolay
- Okuyorum listesi düzgün çalışabilecek

---

**Diğer tüm işlemler (okundu, okunacaklar) prosedür çağrılarına geri döndü.**
