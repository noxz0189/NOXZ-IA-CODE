"use strict";

let csrf = "";
let currentProject = null;
let selectedVersion = null;
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (csrf) headers["X-CSRF-Token"] = csrf;
  const response = await fetch(path, { ...options, headers, credentials: "same-origin" });
  if (!response.ok) {
    let message = `Error ${response.status}`;
    try { message = (await response.json()).detail || message; } catch {}
    throw new Error(message);
  }
  return response;
}

async function refreshAuth() {
  const response = await fetch("/api/me", { credentials: "same-origin" });
  const data = await response.json();
  csrf = data.csrf || "";
  $("login").classList.toggle("hidden", data.authenticated);
  $("studio").classList.toggle("hidden", !data.authenticated);
  if (data.authenticated) {
    await Promise.all([loadProjects(), loadStatus(), loadMediaCapabilities()]);
  }
}

async function loadStatus() {
  const response = await fetch("/api/status");
  const status = await response.json();
  const labels = {
    demo: "MODO DEMO · Plantillas locales, sin IA generativa",
    openai: "IA REAL · Proveedor configurado en servidor",
    invalid: "CONFIGURACIÓN DE IA NO VÁLIDA",
  };
  $("aiMode").textContent = labels[status.ai_mode] || "Modo IA no disponible";
  $("aiMode").classList.toggle("is-real", status.ai_mode === "openai");
}

async function loadMediaCapabilities() {
  try {
    const response = await api("/api/media/capabilities");
    const capabilities = await response.json();
    $("mediaCapabilities").innerHTML = capabilities.map((item) =>
      `<p><b>${escapeHtml(item.name)}</b>: ${item.status === "available" ? "disponible" : "pendiente; no genera archivos"}</p>`
    ).join("");
  } catch (error) {
    $("mediaCapabilities").textContent = error.message;
  }
}

async function loadProjects() {
  try {
    const response = await api("/api/projects");
    const projects = await response.json();
    const container = $("projects");
    container.replaceChildren();
    if (!projects.length) {
      container.textContent = "Todavía no hay proyectos guardados.";
      return;
    }
    for (const project of projects) {
      const button = document.createElement("button");
      button.className = "project-link";
      button.textContent = project.title;
      button.addEventListener("click", () => selectProject(project.id));
      container.append(button);
    }
  } catch (error) {
    $("projects").textContent = error.message;
  }
}

async function loadVersions(projectId) {
  const response = await api(`/api/projects/${projectId}/versions`);
  const versions = await response.json();
  const select = $("versions");
  select.replaceChildren();
  for (const version of versions) {
    const option = document.createElement("option");
    option.value = version.version;
    option.textContent = `v${version.version} · ${version.created_at}`;
    select.append(option);
  }
  selectedVersion = versions[0]?.version ?? null;
}

function renderProject(project) {
  currentProject = project;
  selectedVersion = null;
  $("editor").classList.remove("hidden");
  $("editorTitle").textContent = project.title;
  $("projectTitle").value = project.title || "";
  $("idea").value = project.idea || project.input?.idea || "";
  $("genre").value = project.genre || project.input?.genre || "Aventura";
  $("duration").value = project.duration || project.input?.duration || "1-3 minutos";
  $("style").value = project.style || project.input?.style || "Animación 3D tipo bloques";
  $("format").value = project.format || project.input?.format || "Vertical 9:16";
  $("editTitle").value = project.title || "";
  $("editLogline").value = project.logline || "";
  $("editStory").value = project.story || "";
  $("editCharacters").value = JSON.stringify(project.characters || [], null, 2);
  $("editScenes").value = JSON.stringify(project.scenes || [], null, 2);
  $("editContinuity").value = (project.continuity_rules || []).join("\n");
  $("editorError").textContent = "";
}

async function selectProject(projectId) {
  try {
    const response = await api(`/api/projects/${projectId}`);
    renderProject(await response.json());
    await loadVersions(projectId);
    $("status").textContent = "Proyecto cargado.";
  } catch (error) {
    $("status").textContent = error.message;
  }
}

async function createProject() {
  const payload = {
    title: $("projectTitle").value.trim() || "Nuevo proyecto",
    idea: $("idea").value.trim(),
    genre: $("genre").value,
    duration: $("duration").value,
    style: $("style").value,
    format: $("format").value,
  };
  const response = await api("/api/projects", { method: "POST", body: JSON.stringify(payload) });
  const project = await response.json();
  renderProject(project);
  await Promise.all([loadVersions(project.id), loadProjects()]);
  $("status").textContent = "Proyecto guardado.";
  return project;
}

function collectProject() {
  if (!currentProject) throw new Error("Crea o selecciona un proyecto primero.");
  let characters;
  let scenes;
  try {
    characters = JSON.parse($("editCharacters").value || "[]");
    scenes = JSON.parse($("editScenes").value || "[]");
  } catch {
    throw new Error("Personajes y escenas deben contener JSON válido.");
  }
  if (!Array.isArray(characters) || !Array.isArray(scenes)) {
    throw new Error("Personajes y escenas deben ser listas JSON.");
  }
  return {
    ...currentProject,
    title: $("editTitle").value.trim(),
    idea: $("idea").value.trim(),
    genre: $("genre").value,
    duration: $("duration").value,
    style: $("style").value,
    format: $("format").value,
    logline: $("editLogline").value,
    story: $("editStory").value,
    characters,
    scenes,
    continuity_rules: $("editContinuity").value.split("\n").map((line) => line.trim()).filter(Boolean),
  };
}

async function saveProject(raiseError = false) {
  $("editorError").textContent = "";
  try {
    const project = collectProject();
    const response = await api(`/api/projects/${project.id}`, {
      method: "PUT",
      body: JSON.stringify(project),
    });
    renderProject(await response.json());
    await Promise.all([loadVersions(project.id), loadProjects()]);
    $("status").textContent = "Cambios guardados como una nueva versión.";
    return currentProject;
  } catch (error) {
    $("editorError").textContent = error.message;
    if (raiseError) throw error;
    return null;
  }
}

async function runAIAction(action) {
  $("status").textContent = "Procesando solicitud…";
  $("editorError").textContent = "";
  try {
    if (!currentProject) await createProject();
    if (action !== "generate") await saveProject(true);
    const response = await api(`/api/projects/${currentProject.id}/ai`, {
      method: "POST",
      body: JSON.stringify({ action, instructions: $("instructions").value.trim() }),
    });
    renderProject(await response.json());
    await Promise.all([loadVersions(currentProject.id), loadProjects()]);
    $("status").textContent = currentProject.is_demo
      ? "MODO DEMO: plantilla local; no es una respuesta de IA."
      : `Proyecto actualizado por IA real (${action}).`;
  } catch (error) {
    $("status").textContent = error.message;
  }
}

function download(name, contents, type) {
  const url = URL.createObjectURL(new Blob([contents], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  URL.revokeObjectURL(url);
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

$("loginBtn").addEventListener("click", async () => {
  $("loginError").textContent = "";
  try {
    await api("/api/login", {
      method: "POST",
      body: JSON.stringify({ username: $("username").value, password: $("password").value }),
    });
    await refreshAuth();
  } catch (error) {
    $("loginError").textContent = error.message;
  }
});
$("newProject").addEventListener("click", () => {
  currentProject = null;
  $("editor").classList.add("hidden");
  $("projectTitle").value = "";
  $("idea").value = "";
  $("status").textContent = "Escribe una idea y guarda un proyecto nuevo.";
});
$("createProject").addEventListener("click", async () => {
  try { await createProject(); } catch (error) { $("status").textContent = error.message; }
});
$("generate").addEventListener("click", () => runAIAction("generate"));
$("continueStory").addEventListener("click", () => runAIAction("continue"));
$("reviseStory").addEventListener("click", () => runAIAction("revise"));
$("expandStory").addEventListener("click", () => runAIAction("expand"));
$("saveProject").addEventListener("click", () => saveProject());
$("refresh").addEventListener("click", loadProjects);
$("versions").addEventListener("change", async () => {
  if (!currentProject) return;
  try {
    selectedVersion = Number($("versions").value);
    const response = await api(`/api/projects/${currentProject.id}/versions/${selectedVersion}`);
    renderProject(await response.json());
    selectedVersion = Number($("versions").value);
  } catch (error) { $("editorError").textContent = error.message; }
});
$("restoreVersion").addEventListener("click", async () => {
  if (!currentProject || !selectedVersion) return;
  try {
    const response = await api(`/api/projects/${currentProject.id}/versions/${selectedVersion}/restore`, { method: "POST", body: "{}" });
    renderProject(await response.json());
    await loadVersions(currentProject.id);
    $("status").textContent = "Versión restaurada; se guardó una nueva revisión.";
  } catch (error) { $("editorError").textContent = error.message; }
});
$("exportJson").addEventListener("click", async () => {
  if (!currentProject) return;
  try {
    const project = collectProject();
    download(`nox-project-${project.id}.json`, JSON.stringify(project, null, 2), "application/json");
  } catch (error) { $("editorError").textContent = error.message; }
});
$("exportMarkdown").addEventListener("click", async () => {
  if (!currentProject) return;
  try {
    const project = collectProject();
    if (!await saveProject(true)) return;
    const response = await api(`/api/projects/${project.id}/export?format=markdown`);
    download(`nox-project-${project.id}.md`, await response.text(), "text/markdown");
  } catch (error) { $("editorError").textContent = error.message; }
});
$("exportSrt").addEventListener("click", async () => {
  if (!currentProject) return;
  try {
    const project = collectProject();
    const response = await api("/api/subtitles", {
      method: "POST",
      body: JSON.stringify({ scenes: project.scenes, seconds: Number($("subtitleSeconds").value) }),
    });
    download(`nox-project-${project.id}.srt`, await response.text(), "text/plain");
  } catch (error) { $("editorError").textContent = error.message; }
});
$("logout").addEventListener("click", async () => {
  try {
    await api("/api/logout", { method: "POST", body: "{}" });
  } catch (error) {
    $("status").textContent = `No se pudo cerrar sesión: ${error.message}`;
    return;
  }
  csrf = "";
  currentProject = null;
  await refreshAuth();
});

refreshAuth().catch((error) => { $("loginError").textContent = error.message; });
