(() => {
  "use strict";
  const config = document.getElementById("site-text-overrides");
  if (!config) return;
  let base;
  try { base = JSON.parse(config.textContent); } catch { return; }
  const fields = new Map(), changed = new Map(), targets = new WeakMap();
  function add(key, element, read, write, label) {
    if (!fields.has(key)) fields.set(key, { original: read(), items: [], label });
    fields.get(key).items.push({ element, write });
    targets.set(element, key);
  }
  function textField(key, el, label) {
    add(key, el, () => el.textContent.trim(), value => { el.textContent = value; }, label);
  }
  document.querySelectorAll(".panel[data-panel]").forEach(panel => {
    const id = panel.dataset.panel;
    panel.querySelectorAll(".series-frames .empty-frame[data-title]").forEach(frame => {
      const img = frame.querySelector("img");
      if (!img) return;
      const path = decodeURIComponent(img.getAttribute("src").split("?")[0]);
      add("caption:" + path, frame, () => frame.dataset.title, value => {
        frame.dataset.title = value; img.alt = value;
      }, "Bildunterschrift");
    });
    const h = panel.querySelector(".serie-heading-small");
    if (h && !h.children.length) textField("heading:" + id, h, "Überschrift");
    if (id === "ueber-mich") {
      const selectors = [".vita-about-work h3", ".vita-about-work p", ".vita-section h3", ".vita-year", ".vita-text"];
      selectors.forEach((selector, group) => {
        panel.querySelectorAll(selector).forEach((el, i) => {
          if (!el.children.length) textField("vita:" + group + ":" + i, el, "Vita");
        });
      });
    }
  });
  document.querySelectorAll(".menu-link[data-target]").forEach(el => {
    if (!el.children.length) textField("menu:" + el.dataset.target, el, "Menüpunkt");
  });
  for (const [key, field] of fields) {
    if (Object.hasOwn(base, key) && typeof base[key] === "string") {
      field.original = base[key];
      field.items.forEach(item => item.write(base[key]));
    }
  }
  if (new URLSearchParams(location.search).get("bearbeiten") !== "1") return;
  let selecting = false;
  const style = document.createElement("style");
  style.textContent = "#lb-editor{position:fixed;bottom:12px;left:12px;right:12px;z-index:2147483640;background:#fff;color:#222;border:1px solid #999;border-radius:8px;max-width:760px;margin:auto;padding:12px;box-shadow:0 3px 20px #0003;font:14px/1.5 system-ui,sans-serif;box-sizing:border-box}#lb-editor button,#lb-editor a,#lb-edit-dialog button{font:inherit;padding:7px 10px;border:1px solid #aaa;border-radius:4px;background:white;color:#222;cursor:pointer;text-decoration:none;display:inline-block}#lb-editor button:disabled{opacity:.5;cursor:default}#lb-editor .lb-actions,#lb-edit-dialog .lb-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;align-items:center}#lb-editor [aria-pressed=true]{background:#222;color:white}#lb-editor p{margin:4px 0;font:inherit}body.lb-selecting [data-lb-editable]{cursor:crosshair!important}body.lb-selecting [data-lb-editable]:hover{outline:2px dashed #4779c7!important;outline-offset:3px}#lb-edit-dialog{max-width:min(620px,90vw);width:100%;padding:20px;box-sizing:border-box;border:1px solid #888;border-radius:8px;color:#222;background:white;font:14px/1.5 system-ui,sans-serif}#lb-edit-dialog::backdrop{background:#0007}#lb-edit-dialog textarea{display:block;width:100%;box-sizing:border-box;font:16px/1.5 system-ui,sans-serif;min-height:120px;padding:8px;margin:12px 0;resize:vertical}#lb-edit-dialog h2{font:600 19px/1.4 system-ui,sans-serif;margin:0}#lb-edit-dialog p{font:inherit;margin:8px 0}";
  document.head.append(style);
  for (const field of fields.values()) field.items.forEach(({element}) => element.dataset.lbEditable = "");
  const toolbar = document.createElement("aside");
  toolbar.id = "lb-editor";
  toolbar.innerHTML = '<strong>Texte bearbeiten – private Vorschau</strong><p id="lb-editor-status" role="status">Wähle die Galerie über das Menü. Klicke dann auf „Text auswählen“.</p><div class="lb-actions"><button type="button" id="lb-select" aria-pressed="false">Text auswählen</button><button type="button" id="lb-save" disabled>Änderungen speichern</button><button type="button" id="lb-reset" disabled>Verwerfen</button><a id="lb-exit" href="./">Beenden</a></div>';
  document.body.append(toolbar);
  const status = toolbar.querySelector("#lb-editor-status");
  const select = toolbar.querySelector("#lb-select");
  const save = toolbar.querySelector("#lb-save");
  const reset = toolbar.querySelector("#lb-reset");
  const dialog = document.createElement("dialog");
  dialog.id = "lb-edit-dialog";
  dialog.innerHTML = '<h2 id="lb-dialog-title"></h2><p id="lb-dialog-info"></p><textarea id="lb-dialog-text" aria-label="Text"></textarea><div class="lb-actions"><button type="button" id="lb-apply">Übernehmen</button><button type="button" id="lb-cancel">Abbrechen</button><a id="lb-github" href="https://github.com/kantrida01/Luisa-Banov/edit/main/text_overrides.json" target="_blank" rel="noopener noreferrer" hidden>GitHub öffnen</a></div>';
  document.body.append(dialog);
  const heading = dialog.querySelector("#lb-dialog-title"), info = dialog.querySelector("#lb-dialog-info"), area = dialog.querySelector("textarea"), apply = dialog.querySelector("#lb-apply"), github = dialog.querySelector("#lb-github");
  let editingKey = null;
  let exporting = false;
  function setSelect(value) {
    selecting = value;
    document.body.classList.toggle("lb-selecting", value);
    select.setAttribute("aria-pressed", String(value));
    select.textContent = value ? "Zurück zur Navigation" : "Text auswählen";
    refresh();
  }
  function refresh() {
    save.disabled = !changed.size;
    reset.disabled = !changed.size;
    status.textContent = (changed.size ? changed.size + " ungespeicherte Änderung(en). " : "") +
      (selecting ? "Klicke auf ein Bild, eine Überschrift, einen Menüpunkt oder Vita-Text." : "Wähle eine Galerie über das Menü oder klicke auf „Text auswählen“.");
  }
  function showField(key) {
    editingKey = key; exporting = false;
    const field = fields.get(key);
    heading.textContent = field.label + " bearbeiten";
    info.textContent = "Änderungen werden zunächst nur in deiner Vorschau angezeigt.";
    area.readOnly = false;
    area.value = changed.has(key) ? changed.get(key) : field.original;
    apply.textContent = "Übernehmen";
    github.hidden = true;
    dialog.showModal();
    area.focus();
  }
  select.addEventListener("click", () => setSelect(!selecting));
  document.addEventListener("click", e => {
    if (!selecting || toolbar.contains(e.target) || dialog.contains(e.target)) return;
    let el = e.target;
    while (el && !targets.has(el)) el = el.parentElement;
    if (!el) return;
    e.preventDefault(); e.stopImmediatePropagation();
    showField(targets.get(el));
  }, true);
  dialog.querySelector("#lb-cancel").addEventListener("click", () => dialog.close());
  apply.addEventListener("click", async () => {
    if (exporting) {
      area.focus(); area.select();
      try {
        await navigator.clipboard.writeText(area.value);
        info.textContent = "Kopiert. Öffne GitHub, ersetze den gesamten Dateiinhalt (Strg+A, Strg+V) und klicke auf Commit changes.";
      } catch {
        info.textContent = "Der Text ist markiert. Kopiere ihn mit Strg+C, öffne GitHub und ersetze dort den gesamten Dateiinhalt.";
      }
      return;
    }
    const field = fields.get(editingKey), value = area.value.trim();
    if (value === field.original) changed.delete(editingKey); else changed.set(editingKey, value);
    field.items.forEach(item => item.write(value));
    dialog.close();
    refresh();
  });
  reset.addEventListener("click", () => {
    if (!confirm("Alle noch nicht veröffentlichten Änderungen verwerfen?")) return;
    for (const key of changed.keys()) {
      const field = fields.get(key);
      field.items.forEach(item => item.write(field.original));
    }
    changed.clear(); refresh();
  });
  save.addEventListener("click", async () => {
    save.disabled = true;
    status.textContent = "Prüfe die aktuelle Textdatei auf GitHub …";
    try {
      const url = "https://raw.githubusercontent.com/kantrida01/Luisa-Banov/main/text_overrides.json?t=" + Date.now();
      const response = await fetch(url, {cache:"no-store", credentials:"omit"});
      if (!response.ok) throw new Error("Die aktuelle Textdatei konnte nicht geladen werden.");
      const latest = await response.json();
      for (const [key, value] of changed) {
        if (latest[key] === value) {
          const field = fields.get(key);
          field.original = value;
          base[key] = value;
          changed.delete(key);
        }
      }
      if (!changed.size) {
        refresh();
        status.textContent = "Alle Änderungen sind bereits auf GitHub gespeichert.";
        return;
      }
      for (const [key, value] of changed) {
        if (latest[key] !== base[key]) {
          const field = fields.get(key);
          const current = latest[key] ?? "Keine manuelle Korrektur";
          if (!confirm(field.label + " wurde zwischenzeitlich geändert.\n\nGitHub: " + current + "\n\nDeine Fassung: " + value + "\n\nDeine Fassung übernehmen?")) {
            throw new Error("Speichern abgebrochen. Deine Vorschau bleibt erhalten.");
          }
        }
      }
      const merged = Object.assign(Object.create(null), latest);
      for (const [key, value] of changed) merged[key] = value;
      exporting = true;
      heading.textContent = "Änderungen auf GitHub speichern";
      info.textContent = "1. Text kopieren. 2. GitHub öffnen. 3. Dort alles markieren (Strg+A), einfügen (Strg+V) und Commit changes wählen.";
      area.readOnly = true;
      area.value = JSON.stringify(merged, null, 2) + "\n";
      apply.textContent = "Text kopieren";
      github.hidden = false;
      dialog.showModal();
    } catch (error) {
      status.textContent = error.message || "Speichern nicht möglich.";
      save.disabled = false;
      return;
    }
    refresh();
  });
  window.addEventListener("beforeunload", e => {
    if (changed.size) { e.preventDefault(); e.returnValue = ""; }
  });
  toolbar.querySelector("#lb-exit").addEventListener("click", e => {
    if (changed.size && !confirm("Bearbeitungsmodus verlassen? Die Vorschau wird verworfen. Bereits auf GitHub gespeicherte Änderungen bleiben erhalten.")) e.preventDefault();
    else changed.clear();
  });
})();