// Per-environment settings. This dev default points at the local backend;
// the production deploy (Vercel) ships its own copy with the real API URL.
window.BA_API = 'http://localhost:8000';

// Google sign-in (optional): OAuth Client ID from console.cloud.google.com.
// Public identifier, not a secret. Empty = the Google button stays hidden.
window.BA_GOOGLE_CLIENT_ID = '';
