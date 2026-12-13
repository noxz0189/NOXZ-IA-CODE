const app = document.querySelector("#app");
let me = null;
let projects = [];
let selectedId = null;

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) }
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" })[char]);
}

async function boot() {
  me = await api("/api/me");
  if (!me.authenticated) return renderAuth();
  await loadProjects();
  renderApp();
}

async function loadProjects() {
  projects = await api("/api/projects");
  if (!selectedId && projects.length) selectedId = projects[0].id;
  if (selectedId && !projects.some((project) => project.id === selectedId)) selectedId = projects[0]?.id || null;
}

function renderAuth() {
  app.innerHTML = `
    <section class="card auth-card">
      <p class="brand">NOX <span>CODE</span></p>
      <h1>${me.configured ? "Acceso privado" : "Configura tu administrador"}</h1>
      <p class="error" id="auth-error"></p>
      <form id="auth-form">
        <div class="field">
          <label for="password">Contraseña</label>
          <input id="password" type="password" minlength="8" autocomplete="current-password" required>
        </div>
        <button class="btn" type="submit">${me.configured ? "Entrar" : "Crear acceso"}</button>
      </form>
    </section>`;
  document.querySelector("#auth-form").onsubmit = async (event) => {
    event.preventDefault();
    const password = document.querySelector("#password").value;
    try {
      await api(me.configured ? "/api/login" : "/api/setup", { method: "POST", body: JSON.stringify({ password }) });
      me.authenticated = true;
      await loadProjects();
      renderApp();
    } catch (error) {
      document.querySelector("#auth-error").textContent = error.message;
    }
  };
}

function selectedProject() {
  return projects.find((project) => project.id === selectedId) || null;
}

function renderApp() {
  const project = selectedProject();
  app.innerHTML = `
    <div class="shell">
      <aside class="sidebar">
        <p class="brand">NOX <span>CODE</span></p>
        <button class="btn" id="new-project" style="width:100%">Nuevo proyecto</button>
        <div id="project-list">${projects.length ? projects.map((item) => `
          <button class="project ${item.id === selectedId ? "active" : ""}" data-id="${item.id}">
            <strong>${escapeHtml(item.title)}</strong><small>${escapeHtml(item.status)} · ${escapeHtml(item.format)}</small>
          </button>`).join("") : '<p class="empty">Sin proyectos</p>'}</div>
      </aside>
      <section class="workspace">
        <div id="project-content">${project ? renderProject(project) : '<div class="card empty"><h2>Crea tu primer proyecto</h2><p>Define una premisa y genera un guion con storyboard.</p></div>'}</div>
      </section>
    </div>`;
  bindAppEvents();
  if (project) bindProjectEvents(project);
}

function renderProject(project) {
  return `
    <div class="header">
      <div><h1>${escapeHtml(project.title)}</h1><small>${escapeHtml(project.status)} · ${escapeHtml(project.genre)} · ${escapeHtml(project.format)}</small></div>
      <button class="btn secondary" id="logout">Cerrar sesión</button>
    </div>
    <div class="grid">
      <form class="card" id="project-form">
        <div class="field"><label>Título</label><input name="title" value="${escapeHtml(project.title)}" required></div>
        <div class="field"><label>Premisa</label><textarea name="premise" required>${escapeHtml(project.premise)}</textarea></div>
        <div class="field"><label>Género</label><select name="genre">${["Drama","Comedia","Terror","Ciencia ficción","Acción","Documental"].map((value) => `<option ${project.genre === value ? "selected" : ""}>${value}</option>`).join("")}</select></div>
        <div class="field"><label>Formato</label><select name="format">${["Short film","Episodio","Video corto","Serie"].map((value) => `<option ${project.format === value ? "selected" : ""}>${value}</option>`).join("")}</select></div>
        <div class="field"><label>Tono</label><select name="tone">${["Neutral","Optimista","Oscuro","Intenso","Humorístico","Melancólico"].map((value) => `<option ${project.tone === value ? "selected" : ""}>${value}</option>`).join("")}</select></div>
        <div class="field"><label>Estado</label><select name="status">${["Draft","Generated","In review","Completed"].map((value) => `<option ${project.status === value ? "selected" : ""}>${value}</option>`).join("")}</select></div>
        <div class="btn-row">
          <button class="btn" type="submit">Guardar</button>
          <button class="btn secondary" type="button" id="generate">Generar historia</button>
          <button class="btn danger" type="button" id="delete-project">Eliminar</button>
        </div>
      </form>
      <section class="card">
        <div class="header"><h2>Guion y storyboard</h2><div class="btn-row">
          <button class="btn secondary" id="save-scenes">Guardar escenas</button>
          <button class="btn secondary" id="export-json">JSON</button>
          <button class="btn secondary" id="export-markdown">Markdown</button>
          <button class="btn secondary" id="export-html">PDF / imprimir</button>
        </div></div>
        <div id="scenes">${project.scenes?.length ? project.scenes.map(renderScene).join("") : '<p class="empty">Genera una historia para crear las primeras escenas.</p>'}</div>
      </section>
    </div>`;
}

function renderScene(scene, index) {
  return `<article class="scene" data-index="${index}">
    <div class="scene-number">${index + 1}</div>
    <div>
      <input class="scene-heading" value="${escapeHtml(scene.heading)}" aria-label="Encabezado">
      <textarea class="scene-action" aria-label="Acción">${escapeHtml(scene.action)}</textarea>
      <textarea class="scene-dialogue" aria-label="Diálogo">${escapeHtml(scene.dialogue)}</textarea>
      <div class="scene-meta">
        <input class="scene-visual" value="${escapeHtml(scene.visual)}" aria-label="Visual">
        <input class="scene-duration" type="number" min="1" value="${scene.duration}" aria-label="Duración en segundos">
      </div>
    </div>
  </article>`;
}

function bindAppEvents() {
  document.querySelector("#new-project").onclick = async () => {
    try {
      const project = await api("/api/projects", { method: "POST", body: JSON.stringify({ title: "Nuevo proyecto", premise: "Describe aquí la historia que quieres contar." }) });
      projects.unshift(project);
      selectedId = project.id;
      renderApp();
    } catch (error) { alert(error.message); }
  };
  document.querySelectorAll(".project").forEach((button) => button.onclick = () => {
    selectedId = Number(button.dataset.id);
    renderApp();
  });
  const logout = document.querySelector("#logout");
  if (logout) logout.onclick = async () => {
    await api("/api/logout", { method: "POST" });
    me.authenticated = false;
    renderAuth();
  };
}

function bindProjectEvents(project) {
  document.querySelector("#project-form").onsubmit = async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = Object.fromEntries(form.entries());
    try {
      const updated = await api(`/api/projects/${project.id}`, { method: "PUT", body: JSON.stringify(payload) });
      const index = projects.findIndex((item) => item.id === project.id);
      projects[index] = updated;
      renderApp();
    } catch (error) { alert(error.message); }
  };
  document.querySelector("#generate").onclick = async () => {
    try {
      const updated = await api(`/api/projects/${project.id}/generate`, { method: "POST", body: "{}" });
      const index = projects.findIndex((item) => item.id === project.id);
      projects[index] = updated;
      renderApp();
    } catch (error) { alert(error.message); }
  };
  document.querySelector("#delete-project").onclick = async () => {
    if (!confirm("¿Eliminar este proyecto?")) return;
    await api(`/api/projects/${project.id}`, { method: "DELETE" });
    projects = projects.filter((item) => item.id !== project.id);
    selectedId = projects[0]?.id || null;
    renderApp();
  };
  document.querySelector("#save-scenes").onclick = async () => {
    const scenes = [...document.querySelectorAll(".scene")].map((element) => ({
      heading: element.querySelector(".scene-heading").value,
      action: element.querySelector(".scene-action").value,
      dialogue: element.querySelector(".scene-dialogue").value,
      visual: element.querySelector(".scene-visual").value,
      duration: Number(element.querySelector(".scene-duration").value)
    }));
    try {
      const updated = await api(`/api/projects/${project.id}/scenes`, { method: "PUT", body: JSON.stringify({ scenes }) });
      const index = projects.findIndex((item) => item.id === project.id);
      projects[index] = updated;
      renderApp();
    } catch (error) { alert(error.message); }
  };
  document.querySelector("#export-json").onclick = () => window.open(`/api/projects/${project.id}/export?format=json`, "_blank");
  document.querySelector("#export-markdown").onclick = () => window.open(`/api/projects/${project.id}/export?format=markdown`, "_blank");
  document.querySelector("#export-html").onclick = () => window.open(`/api/projects/${project.id}/export?format=html`, "_blank");
}

boot();
