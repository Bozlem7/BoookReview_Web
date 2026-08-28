import { Router } from 'express';
import haritaRouter from '../modules/harita/harita.routes.js';
import gorevlerRouter from '../modules/gorevler/gorevler.routes.js';
import analizRouter from '../modules/analiz/analiz.routes.js';
import denetimRouter from '../modules/denetim/denetim.routes.js';

const router = Router();

router.get('/health', (_req, res) => {
  res.json({ status: 'ok', service: 'zabita-denetim-api' });
});

router.use('/harita', haritaRouter);
router.use('/gorevler', gorevlerRouter);
router.use('/analiz', analizRouter);
router.use('/denetim', denetimRouter);

export default router;
