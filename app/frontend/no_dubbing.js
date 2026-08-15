// EverAI: bỏ bản rút gọn khi dịch — lọc dubbing khỏi mọi event/response.
// Chạy TRƯỚC bundle để wrap window.dispatchEvent + fetch.
(function () {
  "use strict";

  // 1) Lọc dubbing khỏi CustomEvent (translate-chunk-result, v.v.)
  var _origDispatch = window.dispatchEvent.bind(window);
  window.dispatchEvent = function (evt) {
    try {
      if (evt && evt.detail && typeof evt.detail === "object") {
        if (evt.detail.dubbing !== undefined) evt.detail.dubbing = {};
        if (evt.detail.takes !== undefined) evt.detail.takes = {};
      }
      if (evt && evt.type === "translate-chunk-result") {
        var d = evt.detail || {};
        if (d.dubbing) d.dubbing = {};
      }
    } catch (e) { /* ignore */ }
    return _origDispatch(evt);
  };

  // 2) Lọc dubbing khỏi response của các fetch translate
  var _origFetch = window.fetch.bind(window);
  window.fetch = function (url, opts) {
    return _origFetch(url, opts).then(function (resp) {
      try {
        var isTranslate = String(url).indexOf("translate-segments") >= 0;
        if (!isTranslate) return resp;
        return resp.clone().json().then(function (data) {
          if (data && typeof data === "object") {
            if (data.dubbing) data.dubbing = {};
            if (data.takes) data.takes = {};
          }
          var newResp = new Response(JSON.stringify(data), {
            status: resp.status,
            statusText: resp.statusText,
            headers: resp.headers
          });
          Object.defineProperty(newResp, "url", { value: resp.url });
          return newResp;
        }).catch(function () { return resp; });
      } catch (e) { return resp; }
    });
  };
})();
