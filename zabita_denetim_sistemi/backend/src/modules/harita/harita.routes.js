import { Router } from 'express';
import { pool } from '../../config/db.js';

const router = Router();

router.get('/isletmeler', async (req, res, next) => {
  try {
    const { durumKod } = req.query;
    const params = [];
    let whereClause = '';

    if (durumKod) {
      params.push(durumKod);
      whereClause = 'WHERE d.kod = $1';
    }

    const { rows } = await pool.query(
      `SELECT i.id,
              i.unvan,
              i.mahalle,
              i.sokak,
              i.kapi_no,
              d.kod AS durum_kod,
              d.ad AS durum_ad,
              d.renk_kodu,
              ST_AsGeoJSON(i.konum)::json AS geojson
         FROM isletmeler i
         JOIN durumlar d ON d.id = i.durum_id
         ${whereClause}`,
      params
    );

    res.json({ data: rows });
  } catch (error) {
    next(error);
  }
});

export default router;
