# zabita_denetim_sistemi

Bu klasör, Zabıta Denetim & Coğrafi İşletme Takip Sistemi için başlangıç iskeletini içerir.

## İçerik

- `backend/`: Express tabanlı REST API
- `frontend/`: React (Vite) tabanlı web istemcisi
- `database/init/001_schema.sql`: PostgreSQL + PostGIS şema ve başlangıç durum verileri
- `docker-compose.yml`: PostGIS veritabanını ayağa kaldırır

## Veritabanını Aktif Etme

```bash
cd /home/runner/work/BoookReview_Web/BoookReview_Web/zabita_denetim_sistemi
docker compose up -d
```

Bu komut ile PostGIS servisi açılır ve `database/init/001_schema.sql` otomatik çalışır.

## Backend Çalıştırma

```bash
cd /home/runner/work/BoookReview_Web/BoookReview_Web/zabita_denetim_sistemi/backend
cp .env.example .env
npm install
npm run dev
```

API taban yolu: `http://localhost:4000/api`

### Örnek Endpointler

- `GET /api/health`
- `GET /api/harita/isletmeler`
- `GET /api/gorevler/rutin`
- `GET /api/analiz/ozet`
- `POST /api/denetim/isletme`
- `POST /api/denetim/denetim`

## Frontend Çalıştırma

```bash
cd /home/runner/work/BoookReview_Web/BoookReview_Web/zabita_denetim_sistemi/frontend
npm install
npm run dev
```
