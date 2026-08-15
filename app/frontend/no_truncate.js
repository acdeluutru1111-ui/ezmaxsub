// no_truncate.js — Đảm bảo export & TTS luôn dùng FULL text phụ đề, không bị cắt cụt.
// Load sau no_dubbing.js. Wrap window.fetch (chain trên wrapper của no_dubbing):
//   - /api/transcript/export-video: set linesPerSegment/wordsPerLine rất lớn trên mỗi segment
//     → backend không truncate text theo giới hạn dòng/từ (fix export thiếu chữ).
//   - /api/generate/tts* : clear dubbingText (bản rút gọn) → ép backend dùng translation (full).
// Preview đã được fix trực tiếp trong bundle (bỏ d.length=linesPerSegment trong Cy()).
(function () {
  "use strict";
  var _origFetch = window.fetch.bind(window);
  window.fetch = function (url, opts) {
    try {
      var u = String(url || "");
      var isExport = u.indexOf("export-video") >= 0;
      var isTts = u.indexOf("/api/generate/tts") >= 0;
      if ((isExport || isTts) && opts && typeof opts.body === "string") {
        try {
          var data = JSON.parse(opts.body);
          var segs = data && data.segments;
          if (Array.isArray(segs)) {
            for (var i = 0; i < segs.length; i++) {
              var s = segs[i];
              if (!s) continue;
              if (isExport) {
                s.linesPerSegment = 9999;
                s.wordsPerLine = 9999;
              }
              if (isTts && s.dubbingText !== undefined) {
                s.dubbingText = "";
              }
            }
            var newOpts = Object.assign({}, opts, { body: JSON.stringify(data) });
            return _origFetch(url, newOpts);
          }
        } catch (e) { /* body không phải JSON hợp lệ → bỏ qua */ }
      }
    } catch (e) { /* ignore — never break fetch */ }
    return _origFetch(url, opts);
  };
})();
