import './App.css'

const durumRenkleri = [
  { kod: 'SORUNSUZ', ad: 'Sorunsuz', renk: '#2ECC71' },
  { kod: 'IHTARLI', ad: 'İhtarlı', renk: '#F1C40F' },
  { kod: 'IHTAR_SURESI_DOLMUS', ad: 'İhtar Kontrolü Gelmiş', renk: '#E67E22' },
  { kod: 'RUTIN_BEKLEYEN', ad: 'Rutin Kontrol', renk: '#3498DB' },
  { kod: 'RUTIN_GECIKMIS', ad: 'Rutin Kontrolü Geçmiş', renk: '#1B4F72' },
  { kod: 'CEZALI', ad: 'Cezalı', renk: '#E74C3C' },
  { kod: 'MUHURLU', ad: 'Mühürlü', renk: '#000000' }
]

const moduller = [
  'Görevler',
  'Harita ve Dükkanlar',
  'Analiz & Raporlama',
  'Denetim'
]

function App() {
  return (
    <main className="container">
      <header>
        <h1>Zabıta Denetim & Coğrafi İşletme Takip Sistemi</h1>
        <p>Web/mobil uyumlu kurumsal temel arayüz iskeleti hazır.</p>
      </header>

      <section>
        <h2>Ana Modüller</h2>
        <div className="cards">
          {moduller.map((modul) => (
            <article key={modul} className="card">
              {modul}
            </article>
          ))}
        </div>
      </section>

      <section>
        <h2>Durum / Renk Kodları</h2>
        <div className="legend">
          {durumRenkleri.map((durum) => (
            <div key={durum.kod} className="legendItem">
              <span className="dot" style={{ backgroundColor: durum.renk }} />
              <strong>{durum.ad}</strong>
              <small>{durum.kod}</small>
            </div>
          ))}
        </div>
      </section>
    </main>
  )
}

export default App
