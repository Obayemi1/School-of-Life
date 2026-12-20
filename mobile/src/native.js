// Bundled by esbuild into www/native.js. Runs only inside the Android/iOS app.
// 1) keeps the session token in the iOS Keychain / Android Keystore instead of localStorage
// 2) opens emailed links (https://your-domain/verify?token=...) inside the app
import { SecureStorage } from '@aparajita/capacitor-secure-storage';
import { App } from '@capacitor/app';

const KEY = 'sol_token';

window.SolNative = {
  async getToken() {
    try { return (await SecureStorage.get(KEY)) || null; } catch (e) { return null; }
  },
  async setToken(token) {
    try { token ? await SecureStorage.set(KEY, token) : await SecureStorage.remove(KEY); }
    catch (e) { console.warn('Secure storage failed', e); }
  }
};

App.addListener('appUrlOpen', ev => {
  try {
    const u = new URL(ev.url);
    if (u.pathname === '/verify' || u.pathname === '/reset') window.location.hash = '#' + u.pathname + u.search;
    else if (u.pathname === '/pay-return') window.location.hash = '#/pay' + u.search;   // back from Paystack's page
  } catch (e) { /* ignore malformed links */ }
});
