import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "nox-code-"));
process.env.NOX_DB_PATH = path.join(tempDir, "test.db");
process.env.NODE_ENV = "test";

const { createApp, db } = await import("../server.js");
let server;
let baseUrl;
let cookie;

test.before(async () => {
  server = createApp().listen(0, "127.0.0.1");
  await new Promise((resolve) => server.once("listening", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
});

test.after(async () => {
  await new Promise((resolve) => server.close(resolve));
  db.close();
  fs.rmSync(tempDir, { recursive: true, force: true });
});

async function request(url, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (cookie) headers.Cookie = cookie;
  const response = await fetch(baseUrl + url, { ...options, headers });
  const text = await response.text();
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") && text ? JSON.parse(text) : text;
  return { response, data };
}

test("private setup, login, project generation, editing and exports", async () => {
  let result = await request("/api/me");
  assert.equal(result.data.authenticated, false);
  assert.equal(result.data.configured, false);

  result = await request("/api/setup", {
    method: "POST",
    body: JSON.stringify({ password: "test-password" })
  });
  assert.equal(result.response.status, 201);
  cookie = result.response.headers.get("set-cookie").split(";")[0];

  result = await request("/api/projects", {
    method: "POST",
    body: JSON.stringify({
      title: "La ultima ventana",
      premise: "Una persona descubre que puede hablar con el futuro.",
      genre: "Drama",
      format: "Short film",
      tone: "Melancólico"
    })
  });
  assert.equal(result.response.status, 201);
  const projectId = result.data.id;

  result = await request(`/api/projects/${projectId}/generate`, { method: "POST", body: "{}" });
  assert.equal(result.response.status, 200);
  assert.ok(result.data.scenes.length >= 7);

  result = await request(`/api/projects/${projectId}/export?format=json`);
  assert.equal(result.response.status, 200);
  assert.equal(result.data.title, "La ultima ventana");

  result = await request(`/api/projects/${projectId}/export?format=markdown`);
  assert.equal(result.response.status, 200);

  result = await request(`/api/projects/${projectId}`, {
    method: "PUT",
    body: JSON.stringify({ title: "La ultima ventana", premise: "Una persona descubre que puede hablar con el futuro.", status: "In review" })
  });
  assert.equal(result.data.status, "In review");

  result = await request(`/api/projects/${projectId}/scenes`, {
    method: "PUT",
    body: JSON.stringify({ scenes: [{ heading: "INT. CASA - DIA", action: "Accion editada", dialogue: "Hola", visual: "Plano cerrado", duration: 15 }] })
  });
  assert.equal(result.data.scenes.length, 1);
  assert.equal(result.data.scenes[0].dialogue, "Hola");

  result = await request("/api/logout", { method: "POST", body: "{}" });
  assert.equal(result.data.authenticated, false);
  cookie = null;

  result = await request("/api/projects");
  assert.equal(result.response.status, 401);
});
