import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import routes from './routes/index.js';

const app = express();

app.use(helmet());
app.use(cors());
app.use(express.json());

app.use('/api', routes);

app.use((error, _req, res, _next) => {
  console.error(error);
  res.status(500).json({ message: 'Beklenmeyen bir hata oluştu.' });
});

export default app;
