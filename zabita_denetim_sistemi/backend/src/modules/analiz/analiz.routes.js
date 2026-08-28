import { Router } from 'express';
import { pool } from '../../config/db.js';

const router = Router();

router.get('/ozet', async (_req, res, next) => {
  try {
    const [durumDagilim, mahalleRisk, denetimSayisi] = await Promise.all([
      pool.query(
        `SELECT d.kod, d.ad, d.renk_kodu, COUNT(i.id) AS isletme_sayisi
           FROM durumlar d
           LEFT JOIN isletmeler i ON i.durum_id = d.id
          GROUP BY d.id
          ORDER BY d.id`
      ),
      pool.query(
        `SELECT mahalle,
                COUNT(*) AS toplam_isletme,
                SUM(CASE WHEN durum_id IN (
                    SELECT id FROM durumlar WHERE kod IN ('IHTARLI','IHTAR_SURESI_DOLMUS','CEZALI','MUHURLU')
                ) THEN 1 ELSE 0 END) AS riskli_isletme
           FROM isletmeler
          GROUP BY mahalle
          ORDER BY riskli_isletme DESC, toplam_isletme DESC
          LIMIT 20`
      ),
      pool.query('SELECT COUNT(*) AS toplam_denetim FROM denetimler')
    ]);

    res.json({
      denetimSayisi: Number(denetimSayisi.rows[0]?.toplam_denetim || 0),
      durumDagilim: durumDagilim.rows,
      mahalleRisk: mahalleRisk.rows
    });
  } catch (error) {
    next(error);
  }
});

export default router;
