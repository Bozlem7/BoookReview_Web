CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE durumlar (
    id SERIAL PRIMARY KEY,
    kod VARCHAR(50) UNIQUE NOT NULL,
    ad VARCHAR(50) NOT NULL,
    renk_kodu VARCHAR(20) NOT NULL
);

INSERT INTO durumlar (kod, ad, renk_kodu) VALUES 
('SORUNSUZ', 'Sorunsuz', '#2ECC71'),
('IHTARLI', 'İhtarlı', '#F1C40F'),
('IHTAR_SURESI_DOLMUS', 'İhtar Kontrolü Gelmiş', '#E67E22'),
('RUTIN_BEKLEYEN', 'Rutin Kontrol', '#3498DB'),
('RUTIN_GECIKMIS', 'Rutin Kontrolü Geçmiş', '#1B4F72'),
('CEZALI', 'Cezalı', '#E74C3C'),
('MUHURLU', 'Mühürlü', '#000000')
ON CONFLICT (kod) DO NOTHING;

CREATE TABLE zabita_personel (
    id SERIAL PRIMARY KEY,
    tc_kimlik VARCHAR(11) UNIQUE NOT NULL,
    ad_soyad VARCHAR(100) NOT NULL,
    telefon VARCHAR(15),
    sifre_hash VARCHAR(255) NOT NULL,
    rol VARCHAR(50) DEFAULT 'memur',
    ekip_kodu VARCHAR(20),
    aktif_mi BOOLEAN DEFAULT TRUE,
    olusturulma_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE isletmeler (
    id SERIAL PRIMARY KEY,
    unvan VARCHAR(200) NOT NULL,
    sube_kodu_adi VARCHAR(100),
    sahip_ad_soyad VARCHAR(100) NOT NULL,
    sahip_tc_vkn VARCHAR(11) NOT NULL,
    vergi_dairesi VARCHAR(100),
    iletisim_telefon VARCHAR(15),
    ruhsat_no VARCHAR(50),
    ruhsat_tarihi DATE,
    ruhsat_turu VARCHAR(50),
    nace_kodu VARCHAR(20),
    kapali_alan_m2 NUMERIC(10,2),
    isgaliye_izin_m2 NUMERIC(10,2) DEFAULT 0,
    mahalle VARCHAR(100) NOT NULL,
    sokak VARCHAR(100) NOT NULL,
    kapi_no VARCHAR(20),
    adres_detay TEXT,
    konum GEOMETRY(Point, 4326),
    dukkan_fotograf_url TEXT,
    ruhsat_fotograf_url TEXT,
    durum_id INT REFERENCES durumlar(id) DEFAULT 1,
    son_denetim_tarihi TIMESTAMP,
    olusturulma_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_isletmeler_konum ON isletmeler USING GIST (konum);

CREATE TABLE rutin_denetim_planlari (
    id SERIAL PRIMARY KEY,
    isletme_id INT REFERENCES isletmeler(id) ON DELETE CASCADE,
    sorumlu_personel_id INT REFERENCES zabita_personel(id),
    planlanan_tarih DATE NOT NULL,
    periyot_gun INT DEFAULT 90,
    durum VARCHAR(30) DEFAULT 'planlandi',
    gecikti_mi BOOLEAN DEFAULT FALSE
);

CREATE TABLE denetimler (
    id SERIAL PRIMARY KEY,
    isletme_id INT REFERENCES isletmeler(id) ON DELETE CASCADE,
    personel_id INT REFERENCES zabita_personel(id),
    tutanak_seri_no VARCHAR(50) UNIQUE NOT NULL,
    denetim_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    denetim_turu VARCHAR(100),
    tespit_edilen_kabahat TEXT,
    agir_kusurlu_mu BOOLEAN DEFAULT FALSE,
    fotograf_url TEXT,
    islem_sonucu VARCHAR(50)
);

CREATE TABLE ihtarlar (
    id SERIAL PRIMARY KEY,
    denetim_id INT REFERENCES denetimler(id) ON DELETE CASCADE,
    isletme_id INT REFERENCES isletmeler(id) ON DELETE CASCADE,
    tutanak_no VARCHAR(50) UNIQUE NOT NULL,
    ihtar_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    yasal_sure_gun INT NOT NULL,
    bitis_tarihi DATE NOT NULL,
    yasal_dayanak TEXT,
    aciklama TEXT,
    fotograf_url TEXT,
    durum VARCHAR(30) DEFAULT 'surec_devam_ediyor',
    tamamlandi_mi BOOLEAN DEFAULT FALSE
);

CREATE TABLE cezalar (
    id SERIAL PRIMARY KEY,
    ihtar_id INT REFERENCES ihtarlar(id) ON DELETE SET NULL,
    isletme_id INT REFERENCES isletmeler(id) ON DELETE CASCADE,
    tutanak_seri_no VARCHAR(50) UNIQUE NOT NULL,
    ceza_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    aciklama TEXT,
    delil_fotograf_url TEXT,
    ceza_miktari DECIMAL(10,2),
    encumen_karar_no VARCHAR(50),
    ceza_tekrari_sayisi INT DEFAULT 1,
    odeme_durumu VARCHAR(30) DEFAULT 'odenmedi',
    odeme_tarihi TIMESTAMP,
    itiraz_edildi_mi BOOLEAN DEFAULT FALSE
);

CREATE TABLE muhurlemeler (
    id SERIAL PRIMARY KEY,
    isletme_id INT REFERENCES isletmeler(id) ON DELETE CASCADE,
    denetim_id INT REFERENCES denetimler(id) ON DELETE SET NULL,
    muhur_tutanak_no VARCHAR(50) UNIQUE NOT NULL,
    muhurlenme_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    muhurlenme_gerekcesi TEXT,
    muhur_durumu VARCHAR(30) DEFAULT 'aktif',
    cozum_tarihi TIMESTAMP,
    yetkili_personel_id INT REFERENCES zabita_personel(id)
);

CREATE TABLE resmi_belgeler (
    id SERIAL PRIMARY KEY,
    isletme_id INT REFERENCES isletmeler(id) ON DELETE CASCADE,
    belge_turu VARCHAR(50) NOT NULL,
    referans_id INT NOT NULL,
    pdf_url TEXT,
    olusturan_personel_id INT REFERENCES zabita_personel(id),
    dijital_imza_kodu VARCHAR(100),
    olusturulma_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE gunluk_loglar (
    id SERIAL PRIMARY KEY,
    personel_id INT REFERENCES zabita_personel(id),
    islem_tipi VARCHAR(50),
    detay TEXT,
    islem_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
