# CHII BHAI – Google Sign-In Configuration Guide

CHII BHAI enforces mandatory Google Sign-In using **Android Credential Manager** on the client and **`google-auth`** ID token verification on the FastAPI backend. No Guest Login or hardcoded credentials exist anywhere in the codebase.

## 1. Create Google Cloud OAuth Credentials
1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project named `CHII BHAI`.
3. Go to **APIs & Services → OAuth consent screen**:
   - Choose **External**, set App name to **CHII BHAI**, and add your test user emails while in Testing mode.
4. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID**:
   - **Credential A — Web application** (used as `serverClientId` by Credential Manager and as `GOOGLE_WEB_CLIENT_ID` by the backend):
     - Name: `CHII BHAI Backend Web Client`
     - Copy the generated **Client ID** (`*.apps.googleusercontent.com`).
   - **Credential B — Android**:
     - Package name: `com.chiibhai.cardgame`
     - SHA-1 certificate fingerprint (run from `android/`):
       ```bash
       keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android
       ```
     - Add a second Android OAuth client for your **release** keystore SHA-1 before publishing.

## 2. Configure the FastAPI Backend
1. Copy `backend/.env.example` to `backend/.env`.
2. Set:
   ```env
   GOOGLE_WEB_CLIENT_ID=YOUR_REAL_WEB_CLIENT_ID.apps.googleusercontent.com
   JWT_SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_urlsafe(48))">
   ```
3. Never commit `backend/.env` to Git.

## 3. Configure the Android App
1. Copy `android/local.properties.example` to `android/local.properties`.
2. Set your **Web** Client ID (NOT the Android Client ID!):
   ```properties
   GOOGLE_WEB_CLIENT_ID=YOUR_REAL_WEB_CLIENT_ID.apps.googleusercontent.com
   CHII_BHAI_BASE_URL=http://10.0.2.2:8000/
   CHII_BHAI_WS_URL=ws://10.0.2.2:8000/
   ```
3. Sync Gradle in Android Studio. `BuildConfig.GOOGLE_WEB_CLIENT_ID` is injected automatically at build time.
