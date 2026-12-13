import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import express from "express";
import { DatabaseSync } from "node:sqlite";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const dbPath = process.env.NOX_DB_PATH || path.join(__dirname, "data", "nox.db");
fs.mkdirSync(path.dirname(path.resolve(dbPath)), { recursive: true });

export const db = new DatabaseSync(dbPath);
db.exec(`
  PRAGMA foreign_keys = ON;
  CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    premise TEXT NOT NULL,
    genre TEXT NOT NULL DEFAULT 'Drama',
    format TEXT NOT NULL DEFAULT 'Short film',
    tone TEXT NOT NULL DEFAULT 'Neutral',
    status TEXT NOT NULL DEFAULT 'Draft',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS scenes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    heading TEXT NOT NULL,
    action TEXT NOT NULL,
    dialogue TEXT NOT NULL,
    visual TEXT NOT NULL,
    duration INTEGER NOT NULL DEFAULT 30,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
  );
`);

// Fix the status definition for databases created by an earlier development run.
try {
  db.exec("ALTER TABLE projects ADD COLUMN status TEXT NOT NULL DEFAULT 'Draft'");
} catch {}

function setting(key) {
  return db.prepare("SELECT value FROM settings WHERE key = ?").get(key)?.value;
}

function setSetting(key, value) {
  db.prepare("INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value").run(key, value);
}

function ensureSessionSecret() {
  let secret = setting("session_secret");
  if (!secret) {
    secret = crypto.randomBytes(32).toString("hex");
    setSetting("session_secret", secret);
  }
  return secret;
}

const sessionSecret = ensureSessionSecret();
const SESSION_COOKIE = "nox_session";
const COOKIE_OPTIONS = { httpOnly: true, sameSite: "strict", secure: process.env.NODE_ENV === "production", maxAge: 7 * 24 * 60 * 60 * 1000 };

function hashPassword(password) {
  const salt = crypto.randomBytes(16);
  const hash = crypto.scryptSync(password, salt, 64);
  return `${salt.toString("hex")}:${hash.toString("hex")}`;
}

function verifyPassword(password, stored) {
  if (!stored || !stored.includes(":")) return false;
  const [saltHex, hashHex] = stored.split(":");
  const expected = Buffer.from(hashHex, "hex");
  const actual = crypto.scryptSync(password, Buffer.from(saltHex, "hex"), expected.length);
  return crypto.timingSafeEqual(expected, actual);
}

function sign(value) {
  return `${value}.${crypto.createHmac("sha256", sessionSecret).update(value).digest("base64url")}`;
}

function verify(token) {
  if (!token) return null;
  const dot = token.lastIndexOf(".");
  if (dot < 0) return null;
  const value = token.slice(0, dot);
  const signature = token.slice(dot + 1);
  const expected = crypto.createHmac("sha256", sessionSecret).update(value).digest("base64url");
  const actual = Buffer.from(signature);
  const target = Buffer.from(expected);
  return actual.length === target.length && crypto.timingSafeEqual(actual, target) ? value : null;
}

function parseCookies(req) {
  const result = {};
  for (const part of (req.headers.cookie || "").split(";")) {
    const index = part.indexOf("=");
    if (index > -1) result[part.slice(0, index).trim()] = decodeURIComponent(part.slice(index + 1).trim());
  }
  return result;
}

function isAuthenticated(req) {
  const cookie = parseCookies(req)[SESSION_COOKIE];
  return verify(cookie) === "admin";
}

function requireAuth(req, res, next) {
  if (!isAuthenticated(req)) return res.status(401).json({ error: "Authentication required" });
  next();
}

function setSession(res) {
  res.setHeader("Set-Cookie", `${SESSION_COOKIE}=${encodeURIComponent(sign("admin"))}; HttpOnly; SameSite=Strict; Path=/; Max-Age=${COOKIE_OPTIONS.maxAge / 1000}`);
}

function clearSession(res) {
  res.setHeader("Set-Cookie", `${SESSION_COOKIE}=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0`);
}

function now() {
  return new Date().toISOString();
}

function projectRow(row) {
  if (!row) return null;
  const scenes = db.prepare("SELECT * FROM scenes WHERE project_id = ? ORDER BY position, id").all(row.id).map((scene) => ({
    id: scene.id,
    position: scene.position,
    heading: scene.heading,
    action: scene.action,
    dialogue: scene.dialogue,
    visual: scene.visual,
    duration: scene.duration
  }));
  return { ...row, scenes };
}

function storyBeats(premise, genre, format, tone) {
  const subject = premise.trim().replace(/[.!?]+$/, "");
  const formatName = format.toLowerCase();
  const setup = formatName.includes("series") ? "Plantamos la regla del mundo" : "Presentamos el mundo";
  return [
    { heading: "EXT. LOCALIDAD - DIA", action: `${setup}. ${subject}.`, dialogue: "", visual: "Plano general que muestra el entorno y el tono.", duration: 20 },
    { heading: "INT. ESPACIO PERSONAL - DIA", action: "El protagonista enfrenta una necesidad concreta y revela qué quiere.", dialogue: "Necesito descubrir qué significa esta situación.", visual: "Primer plano de una decisión difícil.", duration: 25 },
    { heading: "INT. PUNTO DE GIRO - DIA", action: "Una oportunidad inesperada cambia el objetivo.", dialogue: "Esto puede cambiarlo todo.", visual: "Detalle visual que anticipa el conflicto.", duration: 30 },
    { heading: "EXT. CAMINO - TARDE", action: "El primer intento falla y obliga a elegir una nueva vía.", dialogue: "No puedo volver atrás ahora.", visual: "Movimiento hacia el horizonte.", duration: 30 },
    { heading: "INT. CONFRONTACION - NOCHE", action: `El conflicto alcanza su punto más alto en tono ${String(tone).toLowerCase()}.`, dialogue: "Tengo que asumir las consecuencias.", visual: "Contraluz y encuadre cerrado.", duration: 35 },
    { heading: "INT. RESOLUCION - NOCHE", action: `El protagonista resuelve el conflicto en clave ${genre}.`, dialogue: "Ahora sé cuál es el siguiente paso.", visual: "Plano amplio que confirma el cambio.", duration: 25 },
    { heading: "EXT. NUEVO COMIENZO - AMANECER", action: "Un último detalle muestra cómo cambió el mundo.", dialogue: "Esto acaba de empezar.", visual: "Plano final y fade to black.", duration: 20 }
  ];
}

export function createApp() {
  const app = express();
  app.disable("x-powered-by");
  app.use(express.json({ limit: "1mb" }));
  app.use(express.static(path.join(__dirname, "public"), { extensions: ["html"] }));

  app.get("/api/status", (_req, res) => {
    res.json({ configured: Boolean(setting("admin_password")), authenticated: false });
  });

  app.get("/api/me", (req, res) => {
    res.json({ authenticated: isAuthenticated(req), configured: Boolean(setting("admin_password")) });
  });

  app.post("/api/setup", (req, res) => {
    if (setting("admin_password")) return res.status(409).json({ error: "The administrator is already configured" });
    const password = typeof req.body.password === "string" ? req.body.password : "";
    if (password.length < 8) return res.status(400).json({ error: "Password must contain at least 8 characters" });
    setSetting("admin_password", hashPassword(password));
    setSession(res);
    res.status(201).json({ authenticated: true });
  });

  app.post("/api/login", (req, res) => {
    const password = typeof req.body.password === "string" ? req.body.password : "";
    if (!verifyPassword(password, setting("admin_password"))) return res.status(401).json({ error: "Invalid password" });
    setSession(res);
    res.json({ authenticated: true });
  });

  app.post("/api/logout", (_req, res) => {
    clearSession(res);
    res.json({ authenticated: false });
  });

  app.get("/api/projects", requireAuth, (_req, res) => {
    const rows = db.prepare("SELECT * FROM projects ORDER BY updated_at DESC").all();
    res.json(rows.map(projectRow));
  });

  app.post("/api/projects", requireAuth, (req, res) => {
    const title = (req.body.title || "").trim();
    const premise = (req.body.premise || "").trim();
    if (!title || !premise) return res.status(400).json({ error: "Title and premise are required" });
    const timestamp = now();
    const result = db.prepare(
      "INSERT INTO projects(title, premise, genre, format, tone, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
    ).run(title, premise, req.body.genre || "Drama", req.body.format || "Short film", req.body.tone || "Neutral", req.body.status || "Draft", timestamp, timestamp);
    res.status(201).json(projectRow(db.prepare("SELECT * FROM projects WHERE id = ?").get(result.lastInsertRowid)));
  });

  app.put("/api/projects/:id", requireAuth, (req, res) => {
    const id = Number(req.params.id);
    const current = db.prepare("SELECT * FROM projects WHERE id = ?").get(id);
    if (!current) return res.status(404).json({ error: "Project not found" });
    const title = (req.body.title ?? current.title).trim();
    const premise = (req.body.premise ?? current.premise).trim();
    if (!title || !premise) return res.status(400).json({ error: "Title and premise are required" });
    db.prepare("UPDATE projects SET title=?, premise=?, genre=?, format=?, tone=?, status=?, updated_at=? WHERE id=?").run(
      title, premise, req.body.genre ?? current.genre, req.body.format ?? current.format,
      req.body.tone ?? current.tone, req.body.status ?? current.status, now(), id
    );
    res.json(projectRow(db.prepare("SELECT * FROM projects WHERE id = ?").get(id)));
  });

  app.delete("/api/projects/:id", requireAuth, (req, res) => {
    const result = db.prepare("DELETE FROM projects WHERE id = ?").run(Number(req.params.id));
    if (!result.changes) return res.status(404).json({ error: "Project not found" });
    res.status(204).end();
  });

  app.post("/api/projects/:id/generate", requireAuth, (req, res) => {
    const id = Number(req.params.id);
    const project = db.prepare("SELECT * FROM projects WHERE id = ?").get(id);
    if (!project) return res.status(404).json({ error: "Project not found" });
    db.prepare("DELETE FROM scenes WHERE project_id = ?").run(id);
    const insert = db.prepare("INSERT INTO scenes(project_id, position, heading, action, dialogue, visual, duration) VALUES (?, ?, ?, ?, ?, ?, ?)");
    const beats = storyBeats(project.premise, project.genre, project.format, project.tone);
    beats.forEach((beat, index) => insert.run(id, index + 1, beat.heading, beat.action, beat.dialogue, beat.visual, beat.duration));
    db.prepare("UPDATE projects SET status='Generated', updated_at=? WHERE id=?").run(now(), id);
    res.json(projectRow(db.prepare("SELECT * FROM projects WHERE id = ?").get(id)));
  });

  app.put("/api/projects/:id/scenes", requireAuth, (req, res) => {
    const id = Number(req.params.id);
    const project = db.prepare("SELECT * FROM projects WHERE id = ?").get(id);
    if (!project) return res.status(404).json({ error: "Project not found" });
    if (!Array.isArray(req.body.scenes)) return res.status(400).json({ error: "Scenes must be an array" });
    db.prepare("DELETE FROM scenes WHERE project_id = ?").run(id);
    const insert = db.prepare("INSERT INTO scenes(project_id, position, heading, action, dialogue, visual, duration) VALUES (?, ?, ?, ?, ?, ?, ?)");
    req.body.scenes.forEach((scene, index) => {
      insert.run(id, index + 1, String(scene.heading || ""), String(scene.action || ""), String(scene.dialogue || ""), String(scene.visual || ""), Number(scene.duration) || 30);
    });
    db.prepare("UPDATE projects SET updated_at=? WHERE id=?").run(now(), id);
    res.json(projectRow(db.prepare("SELECT * FROM projects WHERE id = ?").get(id)));
  });

  app.get("/api/projects/:id/export", requireAuth, (req, res) => {
    const id = Number(req.params.id);
    const project = projectRow(db.prepare("SELECT * FROM projects WHERE id = ?").get(id));
    if (!project) return res.status(404).json({ error: "Project not found" });
    const format = (req.query.format || "markdown").toString();
    if (format === "json") return res.type("application/json").send(JSON.stringify(project, null, 2));

    const markdown = `# ${project.title}\n\n**Premisa:** ${project.premise}\n\n**Genero:** ${project.genre}  \n**Formato:** ${project.format}  \n**Tono:** ${project.tone}\n\n## Guion y storyboard\n\n${project.scenes.map((scene) => `### ${scene.position}. ${scene.heading}\n\n**Accion:** ${scene.action}\n\n**Dialogo:** ${scene.dialogue || "Sin dialogo"}\n\n**Visual:** ${scene.visual}\n\n**Duracion:** ${scene.duration} segundos`).join("\n\n")}\n`;
    if (format === "html") {
      const escapeHtml = (value) => String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
      const escaped = escapeHtml(markdown);
      return res.type("text/html").send(`<!doctype html><html><head><meta charset="utf-8"><title>${escapeHtml(project.title)}</title><style>@media print{button{display:none}}body{max-width:900px;margin:auto;font:16px/1.6 system-ui;padding:40px}h1{border-bottom:2px solid #111}pre{white-space:pre-wrap;font:16px/1.6 system-ui}</style></head><body><button onclick="window.print()">Imprimir / PDF</button><pre>${escaped}</pre></body></html>`);
    }
    res.type("text/plain").send(markdown);
  });

  app.use((req, res, next) => {
    if (req.method === "GET" && req.accepts("html") && !req.path.startsWith("/api/")) return res.sendFile(path.join(__dirname, "public", "index.html"));
    next();
  });

  return app;
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const port = Number(process.env.NOX_PORT || 3000);
  createApp().listen(port, "0.0.0.0", () => console.log(`NOX CODE running at http://localhost:${port}`));
}
