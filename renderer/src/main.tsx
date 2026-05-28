// React giriş noktası — router ile uygulama köküne bağlanır.
import React from 'react';
import ReactDOM from 'react-dom/client';
import { HashRouter } from 'react-router-dom';

import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    {/* Electron file:// ile uyumlu olması için HashRouter */}
    <HashRouter>
      <App />
    </HashRouter>
  </React.StrictMode>,
);
