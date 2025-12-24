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

1. **Otomatik PC Adı Algılama**: Artık sistem otomatik olarak mevcut PC adınızı algılar
   ```python
   server = os.environ.get('COMPUTERNAME', 'localhost')
   ```

2. **SSL Şifreleme Kapatıldı**: Yerel geliştirme ortamı için `Encrypt=no` ayarı yapıldı
   - Bu, yerel SQL Server bağlantılarında SSL sertifika hatalarını önler
   - Yerel geliştirme için güvenlidir

3. **Yedek Güvenlik**: `TrustServerCertificate=yes` ayarı hala mevcut
   - Kendi imzalı sertifikalara güvenir

### Alternatif Çözümler:

`database.py` dosyasında 3 farklı seçenek sunulmuştur:

#### Seçenek 1: Manuel PC Adı (Satır 24)
```python
server = "YeniPCAdınız"  # veya "YeniPCAdınız\\SQLEXPRESS"
```

#### Seçenek 2: Localhost Kullanımı (Satır 27)
```python
server = "localhost"  # veya "127.0.0.1"
```

#### Seçenek 3: Otomatik Algılama (Satır 30) - **ÖNERİLEN**
```python
server = os.environ.get('COMPUTERNAME', 'localhost')
```

## SQL Server Instance Kullanıyorsanız

Eğer SQL Server Express veya Named Instance kullanıyorsanız:

```python
server = f"{os.environ.get('COMPUTERNAME', 'localhost')}\\SQLEXPRESS"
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

1. SQL Server'ın çalıştığından emin olun:
   - Services.msc'yi açın
   - "SQL Server" servisini bulun ve başlatın

2. SQL Server Configuration Manager'da TCP/IP'nin etkin olduğundan emin olun

3. `database.py` dosyasında server değişkenini manuel olarak ayarlayın:
   ```python
   server = "localhost"
   ```

4. Veritabanı adının doğru olduğundan emin olun (BookReviewDB)

## Güvenlik Notu

⚠️ **ÖNEMLİ**: Bu ayarlar yerel geliştirme ortamı içindir. Production ortamında:
- `Encrypt=yes` kullanın
- Geçerli bir SSL sertifikası kullanın
- `TrustServerCertificate=no` yapın
