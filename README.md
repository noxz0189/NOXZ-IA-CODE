# NOX CODE

NOX CODE is a local, single-administrator web app for creating story premises, scripts and storyboards.

## Features

- First-run private administrator setup
- Password hashing with salted scrypt
- SQLite local database
- Project management
- Local deterministic story and scene generation
- Editable script and storyboard fields
- JSON, Markdown and print/PDF export
- Responsive interface

The app does not require API keys or paid services.

## Run locally

Requirements: Node.js 22 or newer.

```bash
npm install
npm start
```

Open `http://localhost:3000` and create the administrator password from the setup screen.

To choose a database location or port:

```bash
cp .env.example .env
NOX_PORT=3000 NOX_DB_PATH=./data/nox.db npm start
```

## Tests

```bash
npm test
```
