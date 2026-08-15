// mergeImportedAudioOverlay: add imported audio overlay to project without losing video state.
function mergeImportedAudioOverlay(project, result) {
  if (!result || result.ok !== true) return project;
  var overlays = Array.isArray(project.overlays) ? project.overlays.slice() : [];
  overlays.push({
    id: result.overlayId,
    type: "audio",
    src: result.audioPath,
    startTime: 0,
    endTime: Number(result.duration) || 0,
    layer: 1,
    volume: 1,
  });
  return Object.assign({}, project, { overlays: overlays });
}

function mergeEveraiOverlays(existing, incoming) {
  var result = Array.isArray(existing) ? existing.slice() : [];
  var seen = new Set(result.map(function (item) { return item && item.id; }));
  (Array.isArray(incoming) ? incoming : []).forEach(function (item) {
    if (!item || !item.id || seen.has(item.id)) return;
    seen.add(item.id);
    result.push(item);
  });
  return result;
}

// EverAI Dubbing — chọn engine CapCut / EverAI, khi EverAI: chọn account + voiceId + style_id.
(function () {
  "use strict";

  var engineSel, accountRow, accountSel, refreshBtn, voiceRow, voiceInput, voiceList, styleRow, styleInput, dubBtn;

  function getSelectedSegmentIds() {
    // Đọc từ input field (user nhập tay: "1-4" hoặc "1,3,5")
    var input = document.getElementById("everai-segment-range");
    if (!input) return [];
    var val = input.value.trim();
    if (!val && window.__ezmaxGetSelectedSegmentIds) {
      var selectedIds = window.__ezmaxGetSelectedSegmentIds();
      if (selectedIds.length) return selectedIds;
    }
    if (!val) return []; // Không chọn câu và không nhập phạm vi = lồng tất cả

    var ids = [];
    var cards = document.querySelectorAll("#segment-container .segment-card");
    if (!cards.length) return [];

    // Parse range: "1-4" hoặc "1,3,5" hoặc "1-3,7,10-12"
    var parts = val.split(",");
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i].trim();
      if (p.indexOf("-") >= 0) {
        var range = p.split("-");
        var start = parseInt(range[0], 10);
        var end = parseInt(range[1], 10);
        for (var j = start; j <= end && j <= cards.length; j++) {
          if (j >= 1) {
            var card = cards[j - 1];
            var id = card.getAttribute("data-id");
            if (id) ids.push(id);
          }
        }
      } else {
        var num = parseInt(p, 10);
        if (num >= 1 && num <= cards.length) {
          var card = cards[num - 1];
          var id = card.getAttribute("data-id");
          if (id) ids.push(id);
        }
      }
    }
    return ids;
  }

  function loadAccounts() {
    if (refreshBtn) refreshBtn.disabled = true;
    fetch("/api/everai/accounts")
      .then(function (r) { return r.json().catch(function () { return { ok: false, accounts: [] }; }); })
      .then(function (d) {
        var accounts = (d && d.accounts) || [];
        if (!accountSel) return;
        var prev = accountSel.value;
        accountSel.innerHTML = "";
        if (accounts.length === 0) {
          var opt = document.createElement("option");
          opt.value = "";
          opt.textContent = "Không có tài khoản EverAI hợp lệ";
          accountSel.appendChild(opt);
        } else {
          accounts.forEach(function (a) {
            var opt = document.createElement("option");
            opt.value = a.email;
            var credits = typeof a.credits === "number" ? a.credits.toFixed(1) : "?";
            opt.textContent = a.email + " (" + credits + " credit)";
            accountSel.appendChild(opt);
          });
          if (prev && accounts.some(function (a) { return a.email === prev; })) {
            accountSel.value = prev;
          }
        }
      })
      .catch(function () {
        if (accountSel) {
          accountSel.innerHTML = "";
          var opt = document.createElement("option");
          opt.value = "";
          opt.textContent = "Lỗi tải tài khoản";
          accountSel.appendChild(opt);
        }
      })
      .finally(function () {
        if (refreshBtn) refreshBtn.disabled = false;
      });
  }

  function loadSpeakers() {
    fetch("/api/everai/speakers")
      .then(function (r) { return r.json().catch(function () { return { ok: false, speakers: [] }; }); })
      .then(function (d) {
        var speakers = (d && d.speakers) || [];
        if (!voiceList) return;
        voiceList.innerHTML = "";
        speakers.forEach(function (s) {
          var opt = document.createElement("option");
          opt.value = s.voice_id;
          opt.label = s.label;
          voiceList.appendChild(opt);
        });
        if (voiceInput && styleInput && voiceInput.value) {
          styleInput.value = voiceInput.value + "_default";
        }
      })
      .catch(function () { /* datalist rỗng — vẫn nhập tay được */ });
  }

  function setEngine(val) {
    var isEverai = val === "everai";
    accountRow.style.display = isEverai ? "flex" : "none";
    voiceRow.style.display = isEverai ? "flex" : "none";
    styleRow.style.display = isEverai ? "flex" : "none";
    if (isEverai) {
      loadAccounts();
      if (voiceList && voiceList.children.length === 0) loadSpeakers();
    }
  }

  function moveImportAudioToToolbar() {
    var importBtn = document.getElementById("import-audio-btn");
    var importInput = document.getElementById("import-audio-input");
    var toolbar = document.querySelector(".canvas-toolbar");
    if (!importBtn || !importInput || !toolbar || toolbar.contains(importBtn)) return;
    var separator = document.createElement("span");
    separator.style.cssText = "width:1px;height:20px;background:var(--border-2);margin:0 3px;";
    importBtn.style.cssText = "height:30px;width:auto;min-width:116px;margin:0;padding:0 11px;border:1px solid rgba(16,185,129,.55);border-radius:7px;background:linear-gradient(135deg,#059669,#0d9488);color:#fff;display:flex;align-items:center;justify-content:center;gap:6px;cursor:pointer;font-size:12px;font-weight:600;";
    importBtn.title = "Import audio vào timeline";
    toolbar.appendChild(separator);
    toolbar.appendChild(importInput);
    toolbar.appendChild(importBtn);
  }

  function init() {
    engineSel = document.getElementById("everai-engine-select");
    accountRow = document.getElementById("everai-account-row");
    accountSel = document.getElementById("everai-account-select");
    refreshBtn = document.getElementById("everai-refresh-accounts");
    voiceRow = document.getElementById("everai-voice-row");
    voiceInput = document.getElementById("everai-voice-input");
    voiceList = document.getElementById("everai-voice-list");
    styleRow = document.getElementById("everai-style-row");
    styleInput = document.getElementById("everai-style-input");
    dubBtn = document.getElementById("everai-dub-btn");
    moveImportAudioToToolbar();
    if (!dubBtn || !engineSel) return;

    engineSel.addEventListener("change", function () { setEngine(engineSel.value); });
    if (refreshBtn) refreshBtn.addEventListener("click", loadAccounts);
    if (voiceInput) {
      voiceInput.addEventListener("input", function () {
        if (styleInput && voiceInput.value) styleInput.value = voiceInput.value + "_default";
      });
    }
    
    loadSpeakers();
    loadAccounts();
    setEngine(engineSel.value);

    // Import Audio button
    var importBtn = document.getElementById("import-audio-btn");
    var importInput = document.getElementById("import-audio-input");
    if (importBtn && importInput) {
      importBtn.addEventListener("click", function () {
        importInput.click();
      });
      importInput.addEventListener("change", function () {
        var file = importInput.files[0];
        if (!file) return;
        importBtn.disabled = true;
        var original = importBtn.innerHTML;
        importBtn.innerHTML =
          '<span class="material-symbols-rounded" style="font-size:18px; animation:spin 1s linear infinite;">progress_activity</span> Đang import...';

        // Upload bytes file thật qua multipart (browser không lộ file.path)
        var fd = new FormData();
        fd.append("audio", file, file.name);
        if (window.__currentProjectId) {
          fd.append("projectId", window.__currentProjectId);
        }
        var flushBeforeImport = window.__ezmaxFlushProjectSave ? window.__ezmaxFlushProjectSave() : Promise.resolve();
        flushBeforeImport.then(function () {
          return fetch("/api/import-audio", {
            method: "POST",
            body: fd,
          });
        })
          .then(function (r) { return r.json().catch(function () { return { ok: false, error: "Response không phải JSON" }; }); })
          .then(function (d) {
            if (d && d.ok) {
              // Merge imported overlay into current editor state (no reload)
              var current = window.__ezmaxGetProjectSnapshot ? window.__ezmaxGetProjectSnapshot() : null;
              var merged = mergeImportedAudioOverlay(current || {}, d);
              if (window.__ezmaxApplyProjectSnapshot) {
                window.__ezmaxApplyProjectSnapshot(merged);
              }
              if (window.__ezmaxFlushProjectSave) {
                window.__ezmaxFlushProjectSave(merged);
              }
              if (window.__ezmaxRefreshTimeline) {
                window.__ezmaxRefreshTimeline();
              }
            } else {
              alert("Lỗi import audio:\n" + ((d && d.error) || "Không rõ lỗi"));
            }
          })
          .catch(function (e) {
            alert("Lỗi mạng: " + e.message);
          })
          .finally(function () {
            importBtn.disabled = false;
            importBtn.innerHTML = original;
            importInput.value = "";
          });
      });
    }

    dubBtn.addEventListener("click", function () {
      if (dubBtn.disabled) return;
      var engine = engineSel.value;

      if (engine === "capcut") {
        alert("Đang ở chế độ CapCut — nút tạo giọng đã bị ẩn. Chuyển sang EverAI để lồng tiếng.");
        return;
      }

      var email = accountSel ? accountSel.value : "";
      if (!email) {
        alert("Vui lòng chọn tài khoản EverAI có credit trước.");
        return;
      }
      var voiceId = (voiceInput ? voiceInput.value.trim() : "") || "vi_male_vanduy_mb";
      var styleId = (styleInput ? styleInput.value.trim() : "") || (voiceId + "_default");

      var segmentIds = getSelectedSegmentIds();
      console.log("[EverAI] segmentIds:", segmentIds.length ? segmentIds : "all");

      dubBtn.disabled = true;
      var original = dubBtn.innerHTML;
      dubBtn.innerHTML =
        '<span class="material-symbols-rounded" style="font-size:20px; animation:spin 1s linear infinite;">progress_activity</span> Đang lồng tiếng... (1-5 phút)';

      var payload = {
        accountEmail: email,
        voiceId: voiceId,
        styleId: styleId,
      };
      if (segmentIds.length) {
        payload.segmentIds = segmentIds;
      }

      var flushBeforeDub = window.__ezmaxFlushProjectSave ? window.__ezmaxFlushProjectSave() : Promise.resolve();
      flushBeforeDub.then(function () {
        return fetch("/api/everai/dub", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
      })
        .then(function (r) {
          return r.json().catch(function () {
            return { ok: false, error: "Response không phải JSON" };
          });
        })
        .then(function (d) {
          if (d && d.ok) {
            alert("Đã lồng tiếng " + (d.total || 0) + " câu!");
            // Merge overlays from dub response into current state (no reload)
            if (d.overlays && window.__ezmaxGetProjectSnapshot) {
              var current = window.__ezmaxGetProjectSnapshot() || {};
              var existing = Array.isArray(current.overlays) ? current.overlays : [];
              var merged = Object.assign({}, current, { overlays: mergeEveraiOverlays(existing, d.overlays) });
              if (window.__ezmaxApplyProjectSnapshot) window.__ezmaxApplyProjectSnapshot(merged);
              if (window.__ezmaxFlushProjectSave) window.__ezmaxFlushProjectSave(merged);
              if (window.__ezmaxRefreshTimeline) window.__ezmaxRefreshTimeline();
              if (window.__ezmaxRefreshPreview) window.__ezmaxRefreshPreview();
            }
          } else {
            var err = (d && d.error) || "Không rõ lỗi";
            alert("Lỗi lồng tiếng EverAI:\n" + err);
          }
        })
        .catch(function (e) {
          alert("Lỗi mạng: " + e.message);
        })
        .finally(function () {
          dubBtn.disabled = false;
          dubBtn.innerHTML = original;
          if (engine === "everai") loadAccounts();
        });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
