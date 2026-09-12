import React from 'react';
import { createRoot } from 'react-dom/client';
import { HashRouter } from 'react-router-dom';
import './assets/styles/index.css';
import App from './App.jsx';
import { ToastProvider } from './app/toast.jsx';
import { AuthProvider } from './auth/AuthContext.jsx';
import { SystemConfigProvider } from './config/system.jsx';

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <HashRouter>
      <ToastProvider>
        <AuthProvider>
          <SystemConfigProvider>
            <App />
          </SystemConfigProvider>
        </AuthProvider>
      </ToastProvider>
    </HashRouter>
  </React.StrictMode>,
);

