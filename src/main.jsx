import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { I18nProvider } from './context/I18nContext'
import { SeenProvider } from './context/SeenContext'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <I18nProvider>
        <SeenProvider>
          <App />
        </SeenProvider>
      </I18nProvider>
    </BrowserRouter>
  </React.StrictMode>,
)
