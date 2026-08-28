import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import { rateLimit } from 'express-rate-limit';
import routes from './routes/index.js';

const app = express();

const apiLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 300,
  standardHeaders: true,
  legacyHeaders: false,
  message: { message: 'Çok fazla istek gönderildi. Lütfen daha sonra tekrar deneyin.' }
});

app.use(helmet());
app.use(cors());
app.use(express.json());
app.use('/api', apiLimiter);

app.use('/api', routes);

app.use((error, _req, res, _next) => {
  console.error(error);
  res.status(500).json({ message: 'Beklenmeyen bir hata oluştu.' });
});

export default app;
