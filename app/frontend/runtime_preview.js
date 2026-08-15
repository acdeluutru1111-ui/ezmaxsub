(function () {
  "use strict";

  const state = {
    active: false,
    sourceVideo: "",
    frameRate: 0,
    frameCount: 0,
    duration: 0,
    isVfr: false,
    previewStartFrame: 2,
    previewEndFrameExclusive: 0,
    previewStartTime: 0,
    previewEndTime: 0,
    fallback: false,
    original: null,
    frameRequest: 0,
    rafRequest: 0,
    syncListeners: []
  };

  const element = (id) => document.getElementById(id);
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

  function getVideo() {
    return element("preview-video");
  }

  function getEffects() {
    const number = (id, fallback) => {
      const value = Number.parseFloat(element(id)?.value ?? "");
      return Number.isFinite(value) ? value : fallback;
    };
    return {
      cropX: clamp(number("export-effect-crop-x", 0), 0, 45),
      cropY: clamp(number("export-effect-crop-y", 0), 0, 45),
      brightness: clamp(number("export-effect-brightness", 0), -1, 1),
      contrast: clamp(number("export-effect-contrast", 1), 0, 3),
      saturation: clamp(number("export-effect-saturation", 1), 0, 3),
      speed: clamp(number("export-effect-speed", 1), 0.25, 4),
      blur: clamp(number("export-effect-blur", 0), 0, 20),
      mirror: element("export-effect-mirror")?.checked === true
    };
  }

  function applyVisualEffects() {
    const frame = element("preview-frame");
    if (!frame) return;
    const effects = getEffects();
    const filters = [
      `brightness(${Math.max(0, 1 + effects.brightness)})`,
      `contrast(${effects.contrast})`,
      `saturate(${effects.saturation})`
    ];
    if (effects.blur) filters.push(`blur(${effects.blur}px)`);
    // One-click Edit always applies the two cheap visual operations that the
    // export fallback uses: horizontal flip and a one-pixel safety crop.
    frame.style.transform = "scaleX(-1)";
    frame.style.filter = filters.join(" ");
    frame.style.clipPath = effects.cropX || effects.cropY
      ? `inset(calc(1px + ${effects.cropY}%) calc(1px + ${effects.cropX}%))`
      : "inset(1px)";
    const video = getVideo();
    if (video) video.playbackRate = effects.speed;
  }

  function clearVisualEffects() {
    const frame = element("preview-frame");
    if (frame && state.original) {
      frame.style.transform = state.original.transform;
      frame.style.filter = state.original.filter;
      frame.style.clipPath = state.original.clipPath;
    }
    const video = getVideo();
    if (video && state.original) video.playbackRate = state.original.playbackRate;
  }

  function setStatus(message, error = false) {
    const status = element("export-oneclick-status");
    if (status) {
      status.textContent = message;
      status.dataset.state = error ? "error" : "ready";
    }
  }

  function stopFrameLoop() {
    const video = getVideo();
    if (video && state.frameRequest && typeof video.cancelVideoFrameCallback === "function") {
      video.cancelVideoFrameCallback(state.frameRequest);
    }
    if (state.rafRequest && typeof cancelAnimationFrame === "function") {
      cancelAnimationFrame(state.rafRequest);
    }
    state.frameRequest = 0;
    state.rafRequest = 0;
  }

  function scheduleFrameLoop() {
    const video = getVideo();
    if (!video || !state.active) return;
    if (typeof video.requestVideoFrameCallback === "function") {
      state.frameRequest = video.requestVideoFrameCallback((_now, metadata) => {
        if (!state.active) return;
        const mediaTime = Number(metadata?.mediaTime ?? video.currentTime) || 0;
        if (mediaTime < state.previewStartTime) {
          video.currentTime = state.previewStartTime;
        } else if (mediaTime >= state.previewEndTime) {
          video.pause();
          video.currentTime = Math.max(state.previewStartTime, state.previewEndTime - (1 / state.frameRate));
          setStatus("Preview runtime đã đến cuối vùng xem.");
          return;
        }
        scheduleFrameLoop();
      });
      return;
    }
    state.rafRequest = requestAnimationFrame(() => {
      if (!state.active) return;
      if (video.currentTime >= state.previewEndTime) {
        video.pause();
        video.currentTime = Math.max(state.previewStartTime, state.previewEndTime - (1 / state.frameRate));
        return;
      }
      scheduleFrameLoop();
    });
  }

  async function readMetadata(sourceVideo) {
    const url = `/api/transcript/preview-metadata?path=${encodeURIComponent(sourceVideo)}`;
    let response;
    try {
      response = await fetch(url);
    } catch (fetchErr) {
      console.warn("[runtime-preview] fetch failed:", fetchErr, "url:", url);
      const error = new Error("Không kết nối được metadata endpoint: " + (fetchErr?.message || fetchErr));
      error.previewFallbackRequired = true;
      throw error;
    }
    let result;
    try {
      result = await response.json();
    } catch (parseErr) {
      console.warn("[runtime-preview] JSON parse failed:", parseErr, "status:", response.status);
      const error = new Error("Metadata endpoint trả về JSON không hợp lệ (HTTP " + response.status + ").");
      error.previewFallbackRequired = true;
      throw error;
    }
    if (!response.ok || !result.ok || !(Number(result.frameRate) > 0) || !(Number(result.frameCount) >= 4)) {
      console.warn("[runtime-preview] metadata check failed:", {
        httpStatus: response.status,
        ok: result?.ok,
        frameRate: result?.frameRate,
        frameCount: result?.frameCount,
        error: result?.error,
        sourceVideo
      });
      const error = new Error(result.error || "Không đọc được metadata video cho preview runtime.");
      error.previewFallbackRequired = true;
      throw error;
    }
    return result;
  }

  async function enter() {
    const video = getVideo();
    const snapshot = window.__ezmaxGetProjectSnapshot?.() || {};
    const sourceVideo = String(snapshot.videoPath || "").trim();
    if (!video || !sourceVideo) throw new Error("Hãy nhập video chính trước khi tạo preview.");

    const metadata = await readMetadata(sourceVideo);
    state.original = {
      currentTime: video.currentTime,
      paused: video.paused,
      playbackRate: video.playbackRate,
      transform: element("preview-frame")?.style.transform || "",
      filter: element("preview-frame")?.style.filter || "",
      clipPath: element("preview-frame")?.style.clipPath || ""
    };
    state.sourceVideo = sourceVideo;
    state.frameRate = Number(metadata.frameRate);
    state.frameCount = Number(metadata.frameCount);
    state.duration = Number(metadata.duration) || video.duration || 0;
    state.isVfr = metadata.isVfr === true;
    state.previewStartFrame = 2;
    state.previewEndFrameExclusive = state.frameCount - 2;
    state.previewStartTime = state.previewStartFrame / state.frameRate;
    // The exclusive boundary is the first frame that must not be shown.
    state.previewEndTime = Math.max(state.previewStartTime, state.previewEndFrameExclusive / state.frameRate);
    state.fallback = false;
    state.active = true;

    const sync = () => {
      if (!state.active) return;
      window.__ezmaxRefreshPreview?.();
      document.dispatchEvent(new CustomEvent("ez:runtime-preview-sync", {
        detail: { time: video.currentTime, playing: !video.paused, rate: video.playbackRate }
      }));
    };
    ["play", "pause", "seeking", "seeked", "ratechange", "timeupdate"].forEach((name) => {
      video.addEventListener(name, sync);
      state.syncListeners.push([name, sync]);
    });

    applyVisualEffects();
    video.currentTime = state.previewStartTime;
    await video.play().catch(() => {});
    scheduleFrameLoop();
    setStatus(state.isVfr
      ? "Đang xem preview runtime (VFR — giới hạn frame gần đúng)."
      : "Đang xem preview runtime — video, audio và các layer không cần render trung gian.");
  }

  function cancel() {
    const video = getVideo();
    stopFrameLoop();
    state.active = false;
    const videoForListeners = getVideo();
    if (videoForListeners) state.syncListeners.splice(0).forEach(([name, listener]) => videoForListeners.removeEventListener(name, listener));
    if (video && state.original) {
      video.pause();
      clearVisualEffects();
      video.currentTime = state.original.currentTime;
      video.playbackRate = state.original.playbackRate;
      if (!state.original.paused) video.play().catch(() => {});
    }
    state.original = null;
    state.sourceVideo = "";
    setStatus("Đã hủy preview runtime; video và timeline trở về trạng thái hiện tại.");
  }

  function notifyProjectChanged() {
    if (state.active) {
      applyVisualEffects();
      window.__ezmaxRefreshPreview?.();
      document.dispatchEvent(new CustomEvent("ez:runtime-preview-changed", { detail: { ...state } }));
    }
  }

  window.EzMaxRuntimePreview = {
    enter,
    cancel,
    isActive: () => state.active,
    state: () => ({ ...state, original: null, frameRequest: 0 }),
    notifyProjectChanged
  };
})();
