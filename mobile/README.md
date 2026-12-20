# School of Life: Android and iOS apps (Capacitor 8)

This folder wraps the website in a native shell. The app bundles the site's files and talks to your hosted backend (`server/server.py`) over HTTPS with a bearer token kept in the Keychain / Keystore.

**Status:** the project files, web build and the token and link logic are written and were tested in a desktop browser. **Nothing here has been built or run on a phone or emulator**, because this machine has no Node, Java, Android SDK or Mac. Treat the first device build as the real test.

## What you need

| For | Install |
|---|---|
| Everything | Node.js 22+, Python 3 (for the web build script) |
| Android | Android Studio (Otter 2025.2.1 or newer), a JDK it bundles |
| iOS | A **Mac** with Xcode 26+, CocoaPods, and an Apple Developer account |

Check the current requirements on the Capacitor environment-setup page before installing; they change between major versions.

## 1. Host the backend first (apps cannot use localhost)

Deploy `server/` to a host with a public **https** address, then set:

```
SOL_PUBLIC_URL=https://api.your-domain.com
SOL_SECURE_COOKIES=1
SOL_ENV=production
SOL_SMTP_HOST / SOL_SMTP_PORT / SOL_SMTP_USER / SOL_SMTP_PASS / SOL_MAIL_FROM
```

The server already allows the app origins (`capacitor://localhost`, `https://localhost`, `http://localhost`). Use a real database and backups before real users arrive (SQLite is fine for a pilot, not for scale).

## 2. First-time setup

```
cd mobile
npm install
npm view @capacitor/core version        # confirm versions in package.json match what npm resolves
SOL_API_BASE=https://api.your-domain.com npm run build
npx cap add android
npx cap add ios                          # Mac only
npm run assets                           # icons and splash from assets/*.png
SOL_API_BASE=https://api.your-domain.com npm run sync
```

Edit `capacitor.config.ts` first: change `appId` (`com.schooloflife.app` is a placeholder) to a reverse-domain you own. It cannot change after publishing.

`npm run build` refuses to run without an `https` API address. `npm run dev:build` (with `SOL_DEV=1`) is for an emulator talking to your computer at `http://10.0.2.2:8000`; never ship a dev build.

## 3. Open and run

```
npm run android      # opens Android Studio; press Run
npm run ios          # opens Xcode (Mac)
```

## 4. Make emailed links open the app

Emails contain `https://your-domain/verify?token=…` and `/reset?token=…`. To open them in the app instead of the browser:

**Android (App Links)**
1. Paste `deeplinks/AndroidManifest-intent-filter.xml` into the `MainActivity` in `android/app/src/main/AndroidManifest.xml`, with your domain.
2. Copy `deeplinks/assetlinks.json.template` to `server/wellknown/assetlinks.json`, put in your package name and your **release signing certificate SHA-256**. The server serves it at `/.well-known/assetlinks.json`.

**iOS (Universal Links)**
1. In Xcode: Signing & Capabilities, add **Associated Domains**, `applinks:your-domain.com`.
2. Copy `deeplinks/apple-app-site-association.template` to `server/wellknown/apple-app-site-association`, put in `TEAMID.bundle.id`.

If you skip this, the links still work: they open in the browser, where the user confirms or resets, then signs in on the app.

## 5. Release builds

- **Android:** Android Studio, Build, Generate Signed Bundle (.aab for Play; .apk for direct install). Keep the keystore and its passwords safe: losing it means you cannot update the app.
- **iOS:** Xcode, Product, Archive, then upload to App Store Connect / TestFlight.

## Before you submit to the stores

- [ ] **Privacy policy** page on your website, linked in both stores.
- [ ] **Data disclosures:** Apple privacy labels and Google Play Data safety (you collect: email, name, learning progress, workbook text).
- [ ] **Account deletion:** in-app (My Learning, Delete my account) is done. Google Play also asks for a **web page** where people can request deletion.
- [ ] **Real email and a real captcha** (Turnstile / hCaptcha) on the production server.
- [ ] **Apple review risk:** apps that are only a website in a shell can be rejected as "minimum functionality". Yours has accounts, bundled content and interactive lessons, which helps, but expect questions. Native additions (push reminders, offline lessons) strengthen the case.
- [ ] Test **YouTube embeds** on a real device. Some videos refuse to play in WebViews; each lesson has a "Watch on YouTube" fallback link.
- [ ] Review of the Nigerian stories and the safety note on the course page (see `pipeline/prompts/04-review-checklist.md`).

## What is in this folder

```
package.json / capacitor.config.ts   project and app id/name
scripts/build_web.py                 copies the site into www/, writes config.js, adds a CSP that only allows your API
scripts/make_icons.py                generates assets/*.png (replace with real artwork when you have it)
src/native.js                        secure token storage + opening emailed links (bundled by esbuild)
deeplinks/                           templates for Android App Links and iOS Universal Links
assets/                              icon and splash source images
www/                                 generated; do not edit
```

## Known gaps

- `src/native.js` calls the `@aparajita/capacitor-secure-storage` plugin (`get`, `set`, `remove`). That API was written from the plugin's documentation and has not been run on a device. If it fails, the app logs a warning and the token will not persist across launches.
- Package versions in `package.json` are ranges I could not install-check here. `npm install` will tell you if one does not resolve.
