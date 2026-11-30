# Music Stream

Music Stream is a full-stack music discovery and personal playlist app. Sign in
with Google to manage your playlists, search for tracks, and play them
through a responsive React interface.

<p align="center">
  <img src="screenshots/home.png" alt="Music Stream home screen with personal playlists and player" width="100%">
</p>
<p align="center"><em>Home — browse your playlists and control playback.</em></p>

<p align="center">
  <img src="screenshots/login.png" alt="Google sign-in screen" width="100%">
</p>
<p align="center"><em>Sign in securely with your Google account.</em></p>

<p align="center">
  <img src="screenshots/search.png" alt="Music search results screen" width="100%">
</p>
<p align="center"><em>Search for songs and explore matching tracks.</em></p>

<p align="center">
  <img src="screenshots/playlist.png" alt="Playlist details and track list" width="100%">
</p>
<p align="center"><em>View a playlist, manage its tracks, and start playback.</em></p>

## Features

- Google sign-in with verified-email checks and JSON Web Token (JWT) sessions
- Private, account-scoped playlists: create, edit, delete, and organize tracks
- Search songs through `yt-dlp` and stream selected tracks
- Responsive home, search, playlist, and now-playing screens
- Playback controls for play/pause, seeking, volume, shuffle, repeat, and queue
- Optional playlist cover uploads directly to Amazon S3 using presigned URLs
- MySQL persistence for users, playlists, songs, and playlist membership
- Redis caching for each signed-in user's home-feed playlist summary
- Synthetic audio fallback when a playable stream is unavailable

## Project layout

```text
music_stream/
├── backend/
│   ├── app/              # FastAPI application and middleware
│   ├── core/             # Environment settings, Redis, and Google OAuth client
│   ├── db/               # SQLAlchemy engine and session
│   ├── models/           # User, playlist, and song tables
│   ├── routers/          # Authentication, playlist, and song endpoints
│   ├── schemas/          # Request models
│   └── services/         # Auth/JWT, playlist, song, Redis cache, and S3 logic
└── frontend/
    └── src/
        ├── components/   # Navigation, playback controls, and modals
        ├── context/      # Authentication state
        ├── screens/      # Login, home, search, playlist, and player views
        └── services/     # API calls and audio playback
```

## Technology

- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy, MySQL/PyMySQL
- **Caching:** Redis (`redis-py`)
- **Authentication:** Google OpenID Connect via Authlib, Starlette sessions,
  PyJWT bearer tokens
- **Music:** `yt-dlp` search and stream URL resolution
- **Image storage:** Amazon S3 and Boto3 (optional)
- **Frontend:** React 18, Vite, Tailwind CSS, Lucide React, HTML5 Audio

## Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer and npm
- A running MySQL server and a database for the app
- A Redis server or managed Redis instance
- A Google OAuth 2.0 Web application client (optional)
- AWS credentials and an S3 bucket only if playlist cover uploads are needed

## Configure Google OAuth

Google sign-in is optional. To enable it, create an OAuth 2.0 client ID of type
**Web application**. For local development, add this authorized redirect URI:

```text
http://127.0.0.1:8000/auth/google/callback
```

Set all three `GOOGLE_*` variables in `backend/.env`; the redirect URI must
exactly match `GOOGLE_REDIRECT_URI`. The frontend uses
`http://localhost:5173` by default; add it as an authorized JavaScript origin
if required by your OAuth client configuration.

## Backend setup

From the repository root, create a virtual environment and install the backend
dependencies:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
```

Use the following as `backend/.env`. If you are starting fresh, copy
`.env.example` to `backend/.env` and update its values:

```dotenv
MYSQL_USER=your_mysql_user
MYSQL_PASSWORD=your_mysql_password
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_SSL=false
MYSQL_DB=your_database_name

# Optional; set all three to enable Google sign-in.
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=
FRONTEND_URL=http://localhost:5173

SESSION_SECRET_KEY=replace_with_a_long_random_secret
JWT_SECRET_KEY=replace_with_a_different_long_random_secret
REDIS_URL=redis://127.0.0.1:6379/0
```

Generate a secret in PowerShell with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`; run it
separately for each secret. Keep this file and the OAuth client secret private.
The backend loads `backend/.env` automatically. `MYSQL_PORT` defaults to
`3306` if omitted. The MySQL user and password must match an account on your
local MySQL server, and the database named by `MYSQL_DB` must exist.
Set `MYSQL_SSL=true` for cloud MySQL services that require TLS, such as TiDB
Cloud Starter. The backend verifies the server certificate using Python's
system certificate store.
The VS Code Python debugger uses this file, while integrated terminals do not
preload a competing `.env`. Close and reopen existing terminals after changing
these settings; already-open terminals retain their previous environment.

For an existing database, apply the statements in
`backend/migrations/20261129_email_password_auth.sql` once before starting the
backend. A fresh database gets the new columns from SQLAlchemy's table
creation.

`REDIS_URL` is required. Use `redis://127.0.0.1:6379/0` for a local Redis
server, or a managed Redis URL such as `rediss://default:password@host:6379`
for a TLS connection. Redis failures are handled as cache misses: reads return
no cached data and writes/deletions are skipped with a warning.

Optional settings for playlist covers:

```dotenv
AWS_REGION=your_aws_region
AWS_BUCKET_NAME=your_s3_bucket_name
# Optional when AWS credentials are already available from the environment
# or an AWS credentials profile. If specifying either, specify both.
AWS_ACCESS_KEY=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_access_key
```

The S3 bucket must allow the browser's cross-origin `PUT` uploads from the
frontend origin. Configure bucket access appropriately for displaying saved
covers. Uploads support JPEG, PNG, and WEBP; the UI limits files to 10 MB.

Start the API from the repository root:

```powershell
uvicorn backend.app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. On startup, SQLAlchemy creates
tables that do not yet exist. It does **not** migrate existing tables: if you
are upgrading an older database, add the nullable `playlists.user_id` column
and its foreign key to `users.uid`, and decide how existing playlists should be
assigned to users. Otherwise, use a fresh database.

### Redis cache behavior

The home-feed endpoint caches playlist summaries by signed-in user:

```text
home_feed:{user_id}
```

Cached entries expire after 300 seconds. The cache is invalidated after
playlist creation, updates, thumbnail changes or deletion, and after a song is
added or removed, so that the user's next home-feed request reflects the latest
database state.

### Playlist query benchmark data

The repository does not include a 200,000-row music dataset. To generate
synthetic playlist data, first create a separate, empty MySQL database (for
example, `music_stream_benchmark`) and grant the configured `MYSQL_USER`
permission to create tables and insert rows in it. Do not use the app database.
For example, from a MySQL admin session, replace `music_stream` with the
configured user name:

```sql
CREATE DATABASE music_stream_benchmark;
GRANT ALL PRIVILEGES ON music_stream_benchmark.* TO 'music_stream'@'%';
```

The seed script refuses to run when `--database` matches `MYSQL_DB` or when
benchmark tables already contain data. It does not delete or overwrite rows.
Run it from the repository root with the backend virtual environment active:

```powershell
python -m backend.scripts.seed_playlist_benchmark --database music_stream_benchmark
```

By default, it creates 1,000 users, 20,000 playlists (20 per user),
20,000 synthetic songs, and 200,000 playlist-song links (10 per playlist).
Adjust the size with `--users`, `--playlists`, `--songs-per-playlist`, and
`--songs`. The script requires the standard `MYSQL_HOST`, `MYSQL_PORT`,
`MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DB` environment variables; its
connection targets only the explicitly provided benchmark database.

## Frontend setup

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend defaults to the API at
`http://127.0.0.1:8000`. To use another API host, create `frontend/.env.local`:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

For S3 cover display, the frontend can also be configured with:

```dotenv
VITE_AWS_BUCKET_NAME=your_s3_bucket_name
VITE_AWS_REGION=your_aws_region
```

The frontend defaults these to `your-music-app-assets` and `ap-southeast-2`.
These values are for constructing cover image URLs; AWS credentials belong
only on the backend or in an AWS credentials provider, never in the frontend.

## Authentication and data access

Email/password registration is available at `POST /auth/register` with an
email, a password of at least 12 characters, and an optional display name.
`POST /auth/login` accepts the email and password. Passwords are stored as
Argon2id hashes; the endpoints return the same bearer-token format used by
Google sign-in.

When Google sign-in is configured, the frontend redirects the browser to
`/auth/google/login`. Google returns to `/auth/google/callback`; the backend
verifies the Google profile, creates or updates the local user, and issues a
JWT. Protected playlist requests are restricted to the signed-in user's
playlists. Tokens expire after 60 minutes; signing out clears the local token.

`FRONTEND_URL` sets the single configured destination for browser-based OAuth
redirects; it defaults to `http://localhost:5173`. The login endpoint ignores
redirect destinations supplied by the request.

Without Google OAuth credentials, the backend starts normally and Google
login returns `503`. Email verification and password reset are not implemented
yet, so add them before using public registration in production.

## API overview

Interactive documentation is available at `http://127.0.0.1:8000/docs` and
`http://127.0.0.1:8000/redoc` while the backend is running.

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/auth/google/login` | Public | Start Google sign-in |
| `GET` | `/auth/google/callback` | OAuth callback | Complete sign-in |
| `POST` | `/auth/register` | Public | Create an email/password account |
| `POST` | `/auth/login` | Public | Sign in with email/password |
| `GET` | `/auth/me` | Bearer token | Get the current user |
| `GET` | `/` | Bearer token | List the current user's playlists |
| `POST` | `/playlists` | Bearer token | Create a playlist |
| `PATCH` | `/playlists/{pid}` | Bearer token | Update playlist details |
| `DELETE` | `/playlists/{pid}` | Bearer token | Delete a playlist |
| `GET` | `/playlists/{pid}` | Bearer token | List songs in a playlist |
| `POST` | `/playlists/{pid}` | Bearer token | Add a song to a playlist |
| `DELETE` | `/playlists/{pid}/songs/{sid}` | Bearer token | Remove a song |
| `PUT` | `/playlists/{pid}/thumbnail/upload-url` | Bearer token | Request a presigned S3 upload URL |
| `PUT` | `/playlists/{pid}/thumbnail` | Bearer token | Save a cover's S3 object key |
| `GET` | `/songs/search?q={query}` | Public | Search YouTube; without `q`, list catalog songs |
| `GET` | `/songs/stream/{youtube_id}` | Public | Resolve and redirect to an audio stream |

## Development and deployment notes

- The backend currently allows all CORS origins and configures session cookies
  for local HTTP development. Before deployment, restrict CORS to trusted
  frontend origins, use HTTPS, and configure secure session cookies.
- Use strong, distinct session and JWT secrets outside local development.
- Do not commit `.env` files or expose database, OAuth, Redis, or AWS credentials.
- Google OAuth must use a verified email address.
- The frontend requires authentication for the library; YouTube search and
  stream resolution are public endpoints.
- `npm run build` in `frontend/` creates the production frontend bundle.
- `backend/locustfile.py` is a basic load-test workload. It does not currently
  obtain a bearer token, so its home-feed and playlist-detail requests receive
  `401`; only its public catalog-search request works without additional auth
  setup.
