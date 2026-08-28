import app from './app.js';
import { pool } from './config/db.js';

const PORT = Number(process.env.PORT || 4000);

async function start() {
  try {
    await pool.query('SELECT 1');
    app.listen(PORT, () => {
      console.log(`API ${PORT} portunda çalışıyor.`);
    });
  } catch (error) {
    console.error('Veritabanı bağlantı hatası:', error.message);
    process.exit(1);
  }
}

start();
