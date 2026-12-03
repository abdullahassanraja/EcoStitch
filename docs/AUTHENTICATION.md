# Accounts and public landing page

The public landing page is available before sign-in. The dashboard and every
project API, including local images, previews, product PDFs and Green Meter
history, require an authenticated session. Account data remains in local SQLite.

## Web sign-in

- Email sign-up: name, email, password (10-128 characters).
- Email login: generic incorrect-credentials response and attempt throttling.
- Password hashes: PBKDF2-HMAC-SHA256 with 600,000 iterations and per-user salt.
- Random opaque seven-day sessions; only token hashes are stored in SQLite.
- Browser session cookie is HttpOnly, SameSite=Lax. Logout revokes the session.
- Project ownership is enforced by the API and private asset routes.
- The first account can explicitly import previous local projects using the
  dashboard banner. Import retains project data and completion history. New
  accounts never inherit legacy or another account's projects automatically.
- Google authorization-code flow: single-use state, browser binding, PKCE, and
  signed ID token verification including audience/issuer/expiry and verified email.
- Google identity does not silently link to an existing password account. Use the
  original password for that email; explicit linking is a separate future feature.

## Google settings

In the private `.env` file, configure `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`,
`GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback` and
`FRONTEND_URL=http://127.0.0.1:8080`. The Google OAuth client must be a Web
application with that exact callback. Add your Google account to test users if
required by your Google Auth Platform audience configuration. Restart the API
after changing environment variables. No client secret is served to browsers.

`GET /auth/google/start` opens Google sign-in. Reaching Google's page only checks
the authorization connection. The client secret/code exchange and a complete
user login are verified only when Google returns a successful callback.

## API

- `GET /auth/config`: public Google client ID and configuration readiness.
- `POST /auth/register`, `POST /auth/login`: credentials; establish web cookie.
- `GET /auth/me`: current user and availability of explicit legacy import.
- `POST /auth/logout`: revoke current session.
- `POST /auth/import-local-projects`: explicit first-account migration.
- `GET /auth/google/start`, `GET /auth/google/callback`: browser Google flow.
- `POST /auth/google/token`: signed Google ID token for native clients.
- Native login sends `X-EcoStitch-Client: native`, receives a session token and
  uses Authorization: Bearer for API calls. Tokens stay in Flutter secure storage.

## Mobile verification

Flutter has a gated sign-in route, email/Google sign-in source, session restore,
logout and authenticated API/image requests. `flutter_secure_storage` and the
pinned Google sign-in plugin are declared in pubspec.yaml. Flutter SDK is absent
here, so run pub get, analyze and device builds before calling mobile verified.
Native Google sign-in additionally needs platform-specific OAuth setup (Android
package/SHA certificate or iOS client/bundle configuration). The web OAuth client
alone does not configure an Android/iOS application. See the plugin's platform
instructions: https://pub.dev/packages/google_sign_in/versions/6.2.2

## Local versus hosted

Local HTTP uses non-Secure cookies for loopback development. When hosting, use
HTTPS, set COOKIE_SECURE=true, configure FRONTEND_URL and the production callback
and register those origins in Google. The bundled launcher still binds to
loopback. Credentials, databases and runtime outputs are ignored by Git.

## Landing facts

UNEP's 2025 textile-waste estimate is 92 million tonnes/year. The daily figure
is a calculated average: 92,000,000 / 365, rounded to approximately 252,000 tonnes.
The page distinguishes textiles from clothing and links the primary source:
https://www.unep.org/en/news-and-stories/story/zero-waste-day-shines-light-fashion-and-textiles


## Verification recorded for this implementation

47 automated checks passed using temporary databases, including account/asset/PDF
isolation, login/logout, session expiry, cross-origin rejection, callback state,
PKCE and verified native tokens. Browser checks passed at 320, 390, 768 and 1440 px
and covered signup, incorrect password, login, reload, logout and authenticated
photo upload through selected-product PDF. Synthetic live test users were removed.
Google's authorization page returned HTTP 200 without a detected configuration
error. A real user completed Google account selection and consent; the successful callback
opened the signed-in private dashboard.
