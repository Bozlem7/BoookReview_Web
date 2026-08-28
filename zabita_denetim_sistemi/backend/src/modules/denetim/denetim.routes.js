import { Router } from 'express';
import { pool } from '../../config/db.js';

const router = Router();

router.post('/isletme', async (req, res, next) => {
  try {
    const {
      unvan,
      sahip_ad_soyad,
      sahip_tc_vkn,
      mahalle,
      sokak,
      kapi_no,
      enlem,
      boylam,
      durum_id = 1
    } = req.body;

    const { rows } = await pool.query(
      `INSERT INTO isletmeler (
        unvan, sahip_ad_soyad, sahip_tc_vkn, mahalle, sokak, kapi_no, durum_id, konum
      ) VALUES ($1,$2,$3,$4,$5,$6,$7, ST_SetSRID(ST_MakePoint($8, $9), 4326))
      RETURNING id, unvan, mahalle, sokak, kapi_no`,
      [unvan, sahip_ad_soyad, sahip_tc_vkn, mahalle, sokak, kapi_no, durum_id, boylam, enlem]
    );

    res.status(201).json({ message: 'İşletme oluşturuldu.', data: rows[0] });
  } catch (error) {
    next(error);
  }
});

router.post('/denetim', async (req, res, next) => {
  try {
    const {
      isletme_id,
      personel_id,
      tutanak_seri_no,
      denetim_turu,
      tespit_edilen_kabahat,
      islem_sonucu
    } = req.body;

    const { rows } = await pool.query(
      `INSERT INTO denetimler (
        isletme_id, personel_id, tutanak_seri_no, denetim_turu, tespit_edilen_kabahat, islem_sonucu
      ) VALUES ($1,$2,$3,$4,$5,$6)
      RETURNING id, isletme_id, tutanak_seri_no, denetim_tarihi, islem_sonucu`,
      [isletme_id, personel_id, tutanak_seri_no, denetim_turu, tespit_edilen_kabahat, islem_sonucu]
    );

    res.status(201).json({ message: 'Denetim kaydı oluşturuldu.', data: rows[0] });
  } catch (error) {
    next(error);
  }
});

export default router;
