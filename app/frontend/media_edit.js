(function () {
  "use strict";

  const clampOpacity = (value) => Math.max(0, Math.min(1, Number.isFinite(Number(value)) ? Number(value) : 1));
  const normalizeMediaEditState = (media) => {
    if (!media || typeof media !== "object") return media;
    return Object.assign({}, media, { mirrorX: media.mirrorX === true, opacity: clampOpacity(media.opacity) });
  };

  let mediaCache = { signature: "", bySrc: new Map() };
  let lastTargetId = "main_video";
  let mainMediaState = null;
  let mainMediaKey = "";
  let saveTimer = null;

  function buildMediaExportFilter(media) {
    const filters = [];
    if (media && media.mirrorX) filters.push("hflip");
    if (media && clampOpacity(media.opacity) < 1) filters.push(`format=rgba,colorchannelmixer=aa=${clampOpacity(media.opacity).toFixed(4)}`);
    return filters.join(",");
  }

  function loadMainMediaState(value) {
    const key = String(value.videoPath || "");
    if (key !== mainMediaKey) {
      mainMediaKey = key;
      let stored = null;
      try { stored = JSON.parse(localStorage.getItem(`ezmax.media.${key}`) || "null"); } catch (_) {}
      mainMediaState = normalizeMediaEditState(stored || value.mainVideoElement || {});
    }
    return normalizeMediaEditState(mainMediaState || value.mainVideoElement || {});
  }

  function snapshot() {
    const value = window.__ezmaxGetProjectSnapshot ? window.__ezmaxGetProjectSnapshot() : {};
    const overlays = Array.isArray(value.overlays) ? value.overlays.map(normalizeMediaEditState) : [];
    return Object.assign({}, value, { overlays, mainVideoElement: loadMainMediaState(value) });
  }

  function selectedId(project) {
    const selected = document.querySelector('[data-id].selected, [data-id].active, [data-id][aria-selected="true"]');
    const domId = selected && selected.getAttribute("data-id");
    if (domId) return domId;
    return project.activeElementId || (Array.isArray(project.selectedElementIds) && project.selectedElementIds.slice(-1)[0]) || lastTargetId;
  }

  function target(project) {
    const id = selectedId(project);
    const overlay = project.overlays.find((item) => String(item.id) === String(id));
    if (overlay) return { kind: "overlay", item: overlay };
    return { kind: "main", item: Object.assign({}, project.mainVideoElement || {}, { id: "main_video" }) };
  }

  function apply(project) {
    if (window.__ezmaxApplyProjectSnapshot) window.__ezmaxApplyProjectSnapshot(project);
    window.__ezmaxRefreshPreview && window.__ezmaxRefreshPreview();
    window.EzMaxRuntimePreview?.notifyProjectChanged();
    window.__ezmaxRefreshTimeline && window.__ezmaxRefreshTimeline();
    window.__ezmaxFlushProjectSave && window.__ezmaxFlushProjectSave().catch(() => {});
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      if (!project.videoPath) return;
      fetch("/api/transcript/auto-save-project", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ videoPath: project.videoPath, projectData: Object.assign({}, project, { videoPath: project.videoPath }) })
      }).catch(() => {});
    }, 250);
  }

  function edit(field, value) {
    const project = snapshot();
    const selected = target(project);
    lastTargetId = selected.item.id || "main_video";
    console.warn("[media-edit] edit()", { field, value, kind: selected.kind, id: selected.item.id, overlayCount: project.overlays.length, lastTargetId });
    selected.item[field] = field === "opacity" ? clampOpacity(value) : value === true;
    if (selected.kind === "overlay") {
      project.overlays = project.overlays.map((item) => String(item.id) === String(selected.item.id) ? normalizeMediaEditState(selected.item) : item);
    } else {
      project.mainVideoElement = normalizeMediaEditState(selected.item);
      mainMediaState = project.mainVideoElement;
      try { localStorage.setItem(`ezmax.media.${mainMediaKey}`, JSON.stringify(mainMediaState)); } catch (_) {}
    }
    apply(project);
    updateControls(project);
  }

  function updateControls(project) {
    const section = document.getElementById("prop-media-edit-section");
    const input = document.getElementById("prop-media-opacity-input");
    const value = document.getElementById("prop-media-opacity-val");
    const mirror = document.getElementById("prop-media-mirror-btn");
    if (!section || !input || !value || !mirror) return;
    const selected = target(project);
    const isMedia = selected.kind === "main" || ["image", "video", "audio"].includes(selected.item.type);
    section.classList.toggle("hidden", !isMedia);
    if (!isMedia) return;
    const opacity = clampOpacity(selected.item.opacity);
    input.value = String(Math.round(opacity * 100));
    value.textContent = `${Math.round(opacity * 100)}%`;
    mirror.textContent = selected.item.mirrorX ? "Bỏ lật ngang" : "Lật ngang";
    mirror.disabled = selected.kind === "overlay" && selected.item.type === "audio";
    const video = document.getElementById("preview-video");
    if (video && selected.kind === "main") {
      video.style.opacity = String(opacity);
      video.style.transform = selected.item.mirrorX ? "scaleX(-1)" : "";
    }
  }

  function rebuildMediaCache() {
    const project = snapshot();
    const visual = project.overlays.filter((item) => item && (item.type === "image" || item.type === "video"));
    const signature = visual.map((item) => `${item.id}:${item.src}:${item.opacity}:${item.mirrorX}`).join("|");
    if (signature === mediaCache.signature) return;
    const bySrc = new Map();
    visual.forEach((item) => { if (item.src) bySrc.set(String(item.src).replace(/\\/g, "/"), item); });
    mediaCache = { signature, bySrc };
  }

  function mediaForSource(source) {
    rebuildMediaCache();
    const src = String(source && source.src || "").replace(/\\/g, "/");
    for (const [path, item] of mediaCache.bySrc) {
      if (src.includes(path) || path.includes(src)) {
        if (item.mirrorX || clampOpacity(item.opacity) < 1) {
          console.warn("[media-edit] mediaForSource HIT", { src: src.slice(0, 80), path: path.slice(0, 80), opacity: item.opacity, mirrorX: item.mirrorX, id: item.id });
        }
        return item;
      }
    }
    return null;
  }

  function installCanvasTransform() {
    if (!window.CanvasRenderingContext2D || CanvasRenderingContext2D.prototype.__ezmaxMediaEdit) return;
    const original = CanvasRenderingContext2D.prototype.drawImage;
    CanvasRenderingContext2D.prototype.drawImage = function (source, ...args) {
      const item = mediaForSource(source);
      if (!item || args.length !== 4 || (!item.mirrorX && clampOpacity(item.opacity) === 1)) return original.call(this, source, ...args);
      const [x, y, width, height] = args;
      this.save();
      this.globalAlpha *= clampOpacity(item.opacity);
      if (item.mirrorX) {
        this.translate(x + width / 2, 0);
        this.scale(-1, 1);
        this.translate(-(x + width / 2), 0);
      }
      original.call(this, source, x, y, width, height);
      this.restore();
    };
    CanvasRenderingContext2D.prototype.__ezmaxMediaEdit = true;
  }

  function install() {
    installCanvasTransform();
    const input = document.getElementById("prop-media-opacity-input");
    const mirror = document.getElementById("prop-media-mirror-btn");
    input && input.addEventListener("input", () => edit("opacity", Number(input.value) / 100));
    mirror && mirror.addEventListener("click", () => {
      const project = snapshot();
      const selected = target(project);
      if (selected.kind === "overlay" && selected.item.type === "audio") return;
      edit("mirrorX", !selected.item.mirrorX);
    });
    document.addEventListener("click", (event) => {
      const row = event.target.closest && event.target.closest("[data-id]");
      if (row && row.getAttribute("data-id")) lastTargetId = row.getAttribute("data-id");
      updateControls(snapshot());
    }, true);
    setInterval(() => updateControls(snapshot()), 500);
    updateControls(snapshot());
  }

  window.normalizeMediaEditState = normalizeMediaEditState;
  window.buildMediaExportFilter = buildMediaExportFilter;
  window.addEventListener("DOMContentLoaded", install, { once: true });
})();
