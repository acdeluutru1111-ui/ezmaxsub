(function () {
  "use strict";

  const MIN_BLUR_SIZE = 2;
  const state = { resize: null };

  function elements() {
    return {
      canvas: document.getElementById("preview-selection-canvas") || document.getElementById("preview-canvas"),
      blurGroup: document.getElementById("prop-blur-group"),
      x: document.getElementById("prop-pos-x-input"),
      y: document.getElementById("prop-pos-y-input"),
      width: document.getElementById("prop-width-input"),
      height: document.getElementById("prop-height-input"),
    };
  }

  function isBlurSelected(parts) {
    return parts.blurGroup && !parts.blurGroup.classList.contains("hidden");
  }

  function numberValue(input, fallback) {
    const value = Number.parseFloat(input?.value ?? "");
    return Number.isFinite(value) ? value : fallback;
  }

  function canvasPoint(event, canvas) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    return {
      x: (event.clientX - rect.left) * (canvas.width / rect.width),
      y: (event.clientY - rect.top) * (canvas.height / rect.height),
      scaleX: canvas.width / rect.width,
      scaleY: canvas.height / rect.height,
    };
  }

  function resizeHandle(point, bounds, threshold) {
    const nearLeft = Math.abs(point.x - bounds.x) <= threshold;
    const nearRight = Math.abs(point.x - (bounds.x + bounds.width)) <= threshold;
    const nearTop = Math.abs(point.y - bounds.y) <= threshold;
    const nearBottom = Math.abs(point.y - (bounds.y + bounds.height)) <= threshold;
    if (nearLeft && nearTop) return "top-left";
    if (nearRight && nearTop) return "top-right";
    if (nearLeft && nearBottom) return "bottom-left";
    if (nearRight && nearBottom) return "bottom-right";
    return null;
  }

  function emit(input, value) {
    if (!input) return;
    input.value = String(Math.max(MIN_BLUR_SIZE, value));
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function beginResize(event) {
    if (event.button !== 0 || state.resize) return;
    const parts = elements();
    if (!parts.canvas || !isBlurSelected(parts)) return;
    const point = canvasPoint(event, parts.canvas);
    if (!point) return;
    const bounds = {
      x: numberValue(parts.x, 0),
      y: numberValue(parts.y, 0),
      width: numberValue(parts.width, 0),
      height: numberValue(parts.height, 0),
    };
    if (bounds.width < MIN_BLUR_SIZE || bounds.height < MIN_BLUR_SIZE) return;
    const handle = resizeHandle(point, bounds, 14 * Math.max(point.scaleX, point.scaleY));
    if (!handle) return;
    state.resize = { parts, handle, start: point, bounds };
    event.preventDefault();
    event.stopImmediatePropagation();
    document.documentElement.style.cursor = handle === "top-left" || handle === "bottom-right" ? "nwse-resize" : "nesw-resize";
  }

  function updateResize(event) {
    const active = state.resize;
    if (!active) return;
    const point = canvasPoint(event, active.parts.canvas);
    if (!point) return;
    const dx = point.x - active.start.x;
    const dy = point.y - active.start.y;
    let { x, y, width, height } = active.bounds;
    if (active.handle.includes("left")) {
      const nextWidth = Math.max(MIN_BLUR_SIZE, width - dx);
      x += width - nextWidth;
      width = nextWidth;
    } else {
      width = Math.max(MIN_BLUR_SIZE, width + dx);
    }
    if (active.handle.includes("top")) {
      const nextHeight = Math.max(MIN_BLUR_SIZE, height - dy);
      y += height - nextHeight;
      height = nextHeight;
    } else {
      height = Math.max(MIN_BLUR_SIZE, height + dy);
    }
    emit(active.parts.x, x);
    emit(active.parts.y, y);
    emit(active.parts.width, width);
    emit(active.parts.height, height);
    event.preventDefault();
    event.stopImmediatePropagation();
  }

  function endResize() {
    if (!state.resize) return;
    state.resize = null;
    document.documentElement.style.cursor = "";
  }

  window.addEventListener("mousedown", beginResize, true);
  window.addEventListener("mousemove", updateResize, true);
  window.addEventListener("mouseup", endResize, true);
})();
