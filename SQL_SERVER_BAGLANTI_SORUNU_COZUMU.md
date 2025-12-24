# SQL Server Bağlantı Sorunu Çözümü

## Sorun Açıklaması

PC adınızı değiştirdikten sonra SQL Server'a bağlanırken aşağıdaki hatayı alıyorsanız:

```
A connection was successfully established with the server, but then an error occurred during the login process. 
(provider: SSL Provider, error: 0 - Sertifika zinciri güvenilmeyen bir yetkili tarafından verildi.)
```

Bu hata, SQL Server'ın SSL sertifikasının eski PC adına göre oluşturulmuş olmasından kaynaklanmaktadır.

## Çözüm

Bu sorun `DemoWebSite/website/database.py` dosyasında yapılan değişikliklerle çözülmüştür.

### Yapılan Değişiklikler:

1. **Localhost Kullanımı**: Server adı olarak `"localhost"` kullanılıyor
   ```python
   server = "localhost"
   ```
   - Bu sayede PC adı değişse bile bağlantı çalışır
   - PC adına bağımlılık ortadan kalkar

2. **SSL Ayarları Korundu**: Güvenlik için şifreleme aktif bırakıldı
   - `Encrypt=yes`: Veri şifreleme aktif (güvenli)
   - `TrustServerCertificate=yes`: Kendi imzalı sertifikalara güvenir
   - Bu kombinasyon hem güvenli hem de PC adı değişikliklerinde çalışır

3. **Cross-Platform Uyumluluk**: `socket` modülü import edildi
   - İsteğe bağlı olarak otomatik hostname algılaması yapılabilir
   - Windows, Linux, macOS uyumlu

### Neden Bu Çözüm?

#### Eski Durum (Hatalı):
```python
server = "CANMANALIMAN"  # veya "BetulOzlem"
Encrypt=yes
TrustServerCertificate=yes
```
**Problem**: PC adı değişince SSL sertifikası eski adı içerdiği için hata veriyordu.

#### Yeni Durum (Çalışıyor):
```python
server = "localhost"
Encrypt=yes
TrustServerCertificate=yes
```
**Avantajlar**:
- ✅ PC adı değişse bile çalışır
- ✅ Veri şifreleme aktif (güvenli)
- ✅ Kendi imzalı sertifikalara güvenir
- ✅ Basit ve anlaşılır

### Alternatif Çözümler:

`database.py` dosyasında 3 farklı seçenek sunulmuştur:

#### Seçenek 1: Manuel PC Adı (Satır 24)
```python
server = "YeniPCAdınız"  # veya "YeniPCAdınız\\SQLEXPRESS"
```
⚠️ **Not**: Her PC adı değişikliğinde güncellemeniz gerekir.

#### Seçenek 2: Localhost Kullanımı (Satır 27) - **ÖNERİLEN**
```python
server = "localhost"  # veya "127.0.0.1"
```
✅ **En iyi seçenek**: PC adından bağımsız, her zaman çalışır.

#### Seçenek 3: Otomatik Hostname Algılama (Satır 30-33)
```python
try:
    server = socket.gethostname()
except Exception:
    server = "localhost"
```
📝 **Not**: Cross-platform çalışır ama localhost kadar güvenilir değildir.

## SQL Server Instance Kullanıyorsanız

Eğer SQL Server Express veya Named Instance kullanıyorsanız:

```python
server = "localhost\\SQLEXPRESS"
```

## Test Etme

Değişiklikleri test etmek için:

1. Uygulamayı başlatın:
   ```bash
   cd DemoWebSite
   python main.py
   ```

2. Tarayıcıda `http://localhost:5000` adresine gidin

3. Giriş yapmayı deneyin

## Sorun Devam Ederse

1. **SQL Server'ın çalıştığından emin olun**:
   - Services.msc'yi açın
   - "SQL Server" servisini bulun ve başlatın

2. **SQL Server Configuration Manager'da TCP/IP'nin etkin olduğundan emin olun**:
   - SQL Server Configuration Manager'ı açın
   - SQL Server Network Configuration → Protocols for [instance]
   - TCP/IP'yi etkinleştirin

3. **Veritabanı adının doğru olduğundan emin olun**:
   - Veritabanı adı: `BookReviewDB`
   - SQL Server Management Studio'da kontrol edin

4. **SQL Server Authentication modunu kontrol edin**:
   - Windows Authentication kullanılıyor (`Trusted_Connection=yes`)
   - SQL Server Mixed Mode'da olmalı veya Windows Authentication aktif olmalı

## Güvenlik Notu

✅ **GÜVENLİ**: Bu ayarlar yerel geliştirme ortamı için güvenlidir:
- `Encrypt=yes`: Veri şifreleme aktif
- `TrustServerCertificate=yes`: Yerel SQL Server'ın kendi imzalı sertifikasına güvenir
- `Trusted_Connection=yes`: Windows Authentication kullanır

⚠️ **Production Ortamı İçin**: 
- Geçerli bir SSL sertifikası kullanın (CA tarafından imzalanmış)
- `TrustServerCertificate=no` yapın
- SQL Authentication kullanıyorsanız güçlü parolalar kullanın
- Firewall kurallarını yapılandırın

## Teknik Detaylar

### SSL Sertifika Hatası Nedeni

SQL Server, ilk kurulumda otomatik olarak kendine özgü bir SSL sertifikası oluşturur. Bu sertifika PC adını (hostname) içerir. PC adı değiştiğinde:

1. SQL Server hala eski PC adını içeren sertifikayı kullanır
2. Client bağlantı kurarken sertifikayı doğrulamaya çalışır
3. Sertifikadaki PC adı ile mevcut PC adı eşleşmez
4. "Certificate chain issued by untrusted authority" hatası oluşur

### Çözüm Mantığı

`TrustServerCertificate=yes` parametresi:
- Sertifika doğrulamasını devre dışı bırakır
- Kendi imzalı sertifikalara güvenir
- Yerel geliştirme için güvenlidir (production'da dikkatli kullanılmalı)

`server = "localhost"` kullanımı:
- PC adından bağımsız çalışır
- Her zaman yerel makineye işaret eder
- En güvenilir seçenektir

