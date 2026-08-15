(function () {
  "use strict";

  const STORAGE_KEY = "ezmaxsub-export-options-v1";
  const ids = {
    strip: "export-strip-sensitive-metadata",
    title: "export-meta-title",
    author: "export-meta-author",
    description: "export-meta-description",
    copyright: "export-meta-copyright",
    date: "export-meta-date",
    keywords: "export-meta-keywords",
    cropX: "export-effect-crop-x",
    cropY: "export-effect-crop-y",
    brightness: "export-effect-brightness",
    contrast: "export-effect-contrast",
    saturation: "export-effect-saturation",
    speed: "export-effect-speed",
    pitch: "export-effect-pitch",
    sharpen: "export-effect-sharpen",
    blur: "export-effect-blur",
    mirror: "export-effect-mirror"
  };

  const previewState = window.ezmaxsubOneClickPreview || { active: false, sourceVideo: "", originalSrc: "", previewPath: "" };
  window.ezmaxsubOneClickPreview = previewState;

  const number = (id, fallback) => {
    const value = Number.parseFloat(document.getElementById(id)?.value ?? "");
    return Number.isFinite(value) ? value : fallback;
  };

  function readOptions() {
    const value = id => String(document.getElementById(id)?.value ?? "").trim();
    return {
      stripSensitiveMetadata: document.getElementById(ids.strip)?.checked !== false,
      metadata: {
        title: value(ids.title),
        author: value(ids.author),
        description: value(ids.description),
        copyright: value(ids.copyright),
        creationDate: value(ids.date),
        keywords: value(ids.keywords)
      },
      effects: {
        crop: { x: Math.max(0, Math.min(45, number(ids.cropX, 0))), y: Math.max(0, Math.min(45, number(ids.cropY, 0))) },
        brightness: Math.max(-1, Math.min(1, number(ids.brightness, 0))),
        contrast: Math.max(0, Math.min(3, number(ids.contrast, 1))),
        saturation: Math.max(0, Math.min(3, number(ids.saturation, 1))),
        speed: Math.max(0.25, Math.min(4, number(ids.speed, 1))),
        pitch: Math.max(0.5, Math.min(2, number(ids.pitch, 1))),
        sharpen: Math.max(0, Math.min(5, number(ids.sharpen, 0))),
        blur: Math.max(0, Math.min(20, number(ids.blur, 0))),
        mirror: document.getElementById(ids.mirror)?.checked === true
      }
    };
  }

  function applyOptions(options) {
    if (!options || typeof options !== "object") return;
    const metadata = options.metadata || {};
    const effects = options.effects || {};
    const fields = {
      [ids.title]: metadata.title,
      [ids.author]: metadata.author,
      [ids.description]: metadata.description,
      [ids.copyright]: metadata.copyright,
      [ids.date]: metadata.creationDate,
      [ids.keywords]: metadata.keywords,
      [ids.cropX]: effects.crop?.x ?? 0,
      [ids.cropY]: effects.crop?.y ?? 0,
      [ids.brightness]: effects.brightness ?? 0,
      [ids.contrast]: effects.contrast ?? 1,
      [ids.saturation]: effects.saturation ?? 1,
      [ids.speed]: effects.speed ?? 1,
      [ids.pitch]: effects.pitch ?? 1,
      [ids.sharpen]: effects.sharpen ?? 0,
      [ids.blur]: effects.blur ?? 0
    };
    Object.entries(fields).forEach(([id, value]) => {
      const element = document.getElementById(id);
      if (element && value !== undefined && value !== null) element.value = String(value);
    });
    const strip = document.getElementById(ids.strip);
    const mirror = document.getElementById(ids.mirror);
    if (strip) strip.checked = options.stripSensitiveMetadata !== false;
    if (mirror) mirror.checked = effects.mirror === true;
    updateOutputs();
  }

  function updateOutputs() {
    ["brightness", "contrast", "saturation", "sharpen", "blur"].forEach(name => {
      const input = document.getElementById(ids[name]);
      const output = document.getElementById(`${ids[name]}-value`);
      if (input && output) output.value = input.value;
    });
  }

  function persist() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(readOptions())); } catch (_) {}
    updateOutputs();
  }

  function randomItem(items) {
    if (window.crypto?.getRandomValues) {
      const values = new Uint32Array(1);
      window.crypto.getRandomValues(values);
      return items[values[0] % items.length];
    }
    return items[Math.floor(Math.random() * items.length)];
  }

  function generateDraftMetadata() {
    const subjects = ["Góc nhìn mới", "Nhật ký hình ảnh", "Khoảnh khắc đáng nhớ", "Câu chuyện hôm nay", "Hành trình khám phá"];
    const styles = ["bản dựng ngắn gọn", "phiên bản biên tập", "video kể chuyện", "bản trình bày trực quan", "video ghi chú"];
    const topics = ["hậu kỳ video", "sáng tạo nội dung", "ghi hình", "chia sẻ kiến thức", "khoảnh khắc đời thường"];
    const title = `${randomItem(subjects)} — ${randomItem(styles)}`;
    const topic = randomItem(topics);
    const description = `${title}. Nội dung được biên tập cho mục đích chia sẻ và lưu trữ, tập trung vào ${topic}.`;
    const keywords = [topic, "video", "biên tập", randomItem(["sáng tạo", "kể chuyện", "hậu kỳ"])].join(", ");
    [[ids.title, title], [ids.description, description], [ids.keywords, keywords]].forEach(([id, value]) => {
      const element = document.getElementById(id);
      if (element) element.value = value;
    });
    persist();
  }

  function setPreviewStatus(message, error = false) {
    const status = document.getElementById("export-oneclick-status");
    if (status) {
      status.textContent = message;
      status.dataset.state = error ? "error" : "ready";
    }
  }

  async function createRenderedFallbackPreview() {
    const video = document.getElementById("preview-video");
    const sourceVideo = String(window.__ezmaxGetProjectSnapshot?.()?.videoPath || "").trim();
    if (!video || !sourceVideo) throw new Error("Hãy nhập video chính trước khi tạo preview.");
    const response = await fetch("/api/transcript/preview-oneclick-edit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sourceVideo })
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok || !result.success || !result.previewPath) {
      throw new Error(result.error || "Không tạo được preview fallback.");
    }
    previewState.originalSrc = video.currentSrc || video.src || "";
    previewState.sourceVideo = sourceVideo;
    previewState.previewPath = result.previewPath;
    previewState.active = true;
    video.src = `/api/transcript/stream-file?path=${encodeURIComponent(result.previewPath)}&t=${Date.now()}`;
    video.load();
    await new Promise((resolve) => video.addEventListener("loadedmetadata", resolve, { once: true }));
    await video.play().catch(() => {});
  }

  async function createOneClickPreview() {
    const button = document.getElementById("export-oneclick-preview-btn");
    const cancel = document.getElementById("export-oneclick-cancel-btn");
    const runtime = window.EzMaxRuntimePreview;
    if (!runtime) {
      setPreviewStatus("Preview runtime chưa sẵn sàng.", true);
      return;
    }
    button && (button.disabled = true, button.textContent = "Đang tạo preview…");
    setPreviewStatus("Đang bật preview runtime…");
    try {
      await runtime.enter();
      previewState.active = runtime.isActive();
      previewState.sourceVideo = runtime.state().sourceVideo || "";
      previewState.previewPath = "";
      button?.classList.add("hidden");
      cancel?.classList.remove("hidden");
    } catch (error) {
      if (error?.previewFallbackRequired) {
        setPreviewStatus("Runtime không hỗ trợ file này; đang tạo fallback preview…");
        try {
          await createRenderedFallbackPreview();
          button?.classList.add("hidden");
          cancel?.classList.remove("hidden");
          setPreviewStatus("Đang xem fallback preview đã render.");
          return;
        } catch (fallbackError) {
          error = fallbackError;
        }
      }
      setPreviewStatus(error?.message || "Không tạo được preview.", true);
    } finally {
      if (button) { button.disabled = false; button.textContent = "Preview One-click"; }
    }
  }

  function cancelOneClickPreview() {
    const button = document.getElementById("export-oneclick-preview-btn");
    const cancel = document.getElementById("export-oneclick-cancel-btn");
    const video = document.getElementById("preview-video");
    const wasRenderedFallback = Boolean(previewState.previewPath);
    window.EzMaxRuntimePreview?.cancel();
    if (wasRenderedFallback && video && previewState.originalSrc) {
      video.pause();
      video.src = previewState.originalSrc;
      video.load();
    }
    previewState.active = false;
    previewState.sourceVideo = "";
    previewState.previewPath = "";
    previewState.originalSrc = "";
    button?.classList.remove("hidden");
    cancel?.classList.add("hidden");
    setPreviewStatus("Đã hủy preview; video chính trở về bản gốc.");
  }

  function installFetchBridge() {
    const originalFetch = window.fetch;
    if (originalFetch.__ezmaxExportEffects) return;
    const wrapped = function (input, init) {
      const url = typeof input === "string" ? input : input?.url || "";
      if (!url.includes("/api/transcript/export-video") || !init?.body) return originalFetch.apply(this, arguments);
      try {
        const payload = JSON.parse(init.body);
        const options = readOptions();
        const preview = window.ezmaxsubOneClickPreview;
        options.oneClickEdit = preview?.active === true;
        payload.exportOptions = options;
        payload.stripSensitiveMetadata = options.stripSensitiveMetadata;
        payload.publicationMetadata = options.metadata;
        payload.effects = options.effects;
        payload.speed = options.effects.speed;
        payload.oneClickEdit = options.oneClickEdit;
        if (options.oneClickEdit && preview?.sourceVideo) payload.sourceVideo = preview.sourceVideo;
        init = { ...init, body: JSON.stringify(payload) };
        persist();
      } catch (_) {}
      return originalFetch.call(this, input, init);
    };
    wrapped.__ezmaxExportEffects = true;
    window.fetch = wrapped;
  }

  function install() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) { try { applyOptions(JSON.parse(saved)); } catch (_) {} }
    Object.values(ids).forEach(id => document.getElementById(id)?.addEventListener("input", persist));
    Object.values(ids).forEach(id => document.getElementById(id)?.addEventListener("change", () => {
      persist();
      window.EzMaxRuntimePreview?.notifyProjectChanged();
    }));
    Object.values(ids).forEach(id => document.getElementById(id)?.addEventListener("input", () => {
      window.EzMaxRuntimePreview?.notifyProjectChanged();
    }));
    document.getElementById("export-meta-draft-btn")?.addEventListener("click", generateDraftMetadata);
    document.getElementById("export-oneclick-preview-btn")?.addEventListener("click", createOneClickPreview);
    document.getElementById("export-oneclick-cancel-btn")?.addEventListener("click", cancelOneClickPreview);
    installFetchBridge();
    updateOutputs();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", install, { once: true });
  else install();
})();
