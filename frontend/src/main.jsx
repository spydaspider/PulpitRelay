import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import App from './App.jsx';
import Projector from './Projector.jsx';
import MemberLibrary from './MemberLibrary.jsx';

const path = window.location.pathname;

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {path === '/display' ? (
      <Projector />
    ) : path === '/library' ? (
      <MemberLibrary />
    ) : (
      <App />
    )}
  </StrictMode>
);