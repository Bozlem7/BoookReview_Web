# BoookReview Web

BoookReview Web, kullanıcıların kitapları keşfedebildiği, arayabildiği, okuma durumlarını takip edebildiği ve kitap detaylarını görüntüleyebildiği Flask tabanlı bir web uygulamasıdır.

## Özellikler

- Kullanıcı kayıt / giriş / çıkış işlemleri
- Kitap listesi ve kitap detay sayfası
- Kitap arama (isim ve yazar bazlı)
- “Okuyorum”, “Okudum”, “Okuyacaklarım” takibi
- Favori kitaplara ekleme
- Hesap yönetimi (şifre değiştirme / sıfırlama)
- Türkçe karakter uyumlu içerik desteği

## Teknolojiler

- Python
- Flask
- Flask-Login
- Flask-SQLAlchemy
- PyODBC
- Microsoft SQL Server

## Proje Yapısı

```text
DemoWebSite/
├── main.py
├── website/
│   ├── __init__.py
│   ├── auth.py
│   ├── views.py
│   ├── database.py
│   ├── models.py
│   ├── templates/
│   └── static/
└── test_*.py