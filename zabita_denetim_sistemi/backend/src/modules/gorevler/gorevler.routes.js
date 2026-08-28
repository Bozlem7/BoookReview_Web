import { Router } from 'express';
import { pool } from '../../config/db.js';

const router = Router();

router.get('/rutin', async (req, res, next) => {
  try {
    const { gecikmis } = req.query;
    const filterGecikmis = gecikmis === undefined ? null : gecikmis === 'true';

    const params = [];
    let whereClause = '';
    if (filterGecikmis !== null) {
      params.push(filterGecikmis);
      whereClause = 'WHERE r.gecikti_mi = $1';
    }

    const { rows } = await pool.query(
      `SELECT r.id,
              r.isletme_id,
              i.unvan,
              r.planlanan_tarih,
              r.periyot_gun,
              r.durum,
              r.gecikti_mi,
              z.ad_soyad AS sorumlu_personel
         FROM rutin_denetim_planlari r
         JOIN isletmeler i ON i.id = r.isletme_id
         LEFT JOIN zabita_personel z ON z.id = r.sorumlu_personel_id
         ${whereClause}
         ORDER BY r.planlanan_tarih ASC`,
      params
    );

    res.json({ data: rows });
  } catch (error) {
    next(error);
  }
});

export default router;
