import type { CapacitorConfig } from '@capacitor/cli';

// SOL_DEV=1 lets the Android emulator talk to a plain-http server on your computer (http://10.0.2.2:8000).
// Never build a release with SOL_DEV set.
const dev = process.env.SOL_DEV === '1';

const config: CapacitorConfig = {
  // CHANGE THESE before the first store build. appId must be a reverse-domain you own, and cannot be changed later once published.
  appId: 'com.schooloflife.app',
  appName: 'School of Life',
  webDir: 'www',
  server: dev
    ? { androidScheme: 'http', cleartext: true }   // dev only
    : { androidScheme: 'https' },                  // app origin is https://localhost (Android) / capacitor://localhost (iOS)
  plugins: {
    SplashScreen: { launchShowDuration: 1200, backgroundColor: '#faf7f0', showSpinner: false }
  }
};

export default config;
