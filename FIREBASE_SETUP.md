# Anvil & Altar Radio (AA-2400) — Firebase Setup (5 Steps)

Optional, zero-risk live listener presence and anonymous usage stats. Until you paste your config below, zero Firebase scripts load and the radio runs identically offline/unconfigured.

## 1. Create a Realtime Database
1. Open [Firebase Console](https://console.firebase.google.com/) and select your project (or create a free Spark-plan project).
2. Go to **Build → Realtime Database → Create Database** (pick **US-central1** or nearest region, start in **Locked mode**).
3. Copy your database URL (looks like `https://YOUR-PROJECT-default-rtdb.firebaseio.com`).

## 2. Register a Web App & Copy Config
1. Go to **Project Settings (gear icon) → General → Your apps → Web (`</>`)**.
2. Register `Anvil & Altar Radio` and copy the `firebaseConfig` object.

## 3. Paste Config into `index.html` and `stats.html`
Replace the placeholder `FIREBASE_CONFIG` values near the top of `<script>` in both:
- `index.html`
- `stats.html`

## 4. Paste Security Rules
1. In **Realtime Database → Rules**, paste the contents of `database.rules.json` and click **Publish**.
2. *Optional privacy tightening:* To restrict `/stats` reads to only your signed-in admin account instead of an unlisted `stats.html` URL, change `"stats": { ".read": true, ... }` to `"stats": { ".read": "auth != null", ... }` and enable Google Auth in Firebase Console.

## 5. Deploy & Open Dashboard
Push the updated files to GitHub Pages. Open `https://lynxxes.github.io/<your-repo>/stats.html` to view live listeners and anonymous counts.
