/* ai-go-app-present：業務提案頁的互動。全部在瀏覽器裡完成——不呼叫任何網路、不送出任何資料；
 * 客戶按「傳給顧問」時只是把回覆文字交給手機的分享選單（或複製到剪貼簿），由客戶自己傳。 */
(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("p-data").textContent);
  var KEY = "aigo-proposal:" + D.key;
  var S = { items: {}, answers: {}, note: "" };
  var LABEL = { change: "這項要改", skip: "先不用" };
  try {
    var saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved && typeof saved === "object") {
      S.items = saved.items || {}; S.answers = saved.answers || {}; S.note = saved.note || "";
    }
  } catch (e) { /* 無痕或被擋：不記就好 */ }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* 同上 */ } }
  function $(id) { return document.getElementById(id); }
  function changed() { return D.items.filter(function (i) { return S.items[i.id]; }); }

  function message() {
    var ch = changed(), lines = ["【" + D.client + "｜" + D.doc + "】" + D.made + " 版"];
    if (!ch.length) lines.push("全部照這樣進行。");
    else {
      lines.push("大致照這樣進行，有 " + ch.length + " 項想調整：");
      ch.forEach(function (i) { lines.push("・" + i.id + " " + i.title + "：" + LABEL[S.items[i.id]]); });
      if (D.items.length > ch.length) lines.push("其他 " + (D.items.length - ch.length) + " 項照這樣進行。");
    }
    D.questions.forEach(function (q, qi) { if (S.answers[qi]) lines.push(q + " " + S.answers[qi]); });
    if (S.note.trim()) lines.push("補充：" + S.note.trim());
    return lines.join("\n");
  }

  function render() {
    var ch = changed(), n = ch.length;
    $("p-count").textContent = n;
    $("p-count").parentNode.classList.toggle("has", n > 0);
    $("p-sum").textContent = n ? n + " 項要調整" : "目前都照這樣";
    $("p-state").textContent = n
      ? "目前：" + n + " 項要調整（" + ch.map(function (i) { return i.id + " " + LABEL[S.items[i.id]]; }).join("、") + "）"
      : "目前：全部照這樣進行";
    document.querySelectorAll(".items li[data-id]").forEach(function (li) {
      var v = S.items[li.getAttribute("data-id")];
      li.classList.toggle("changed", !!v);
      li.querySelectorAll("button[data-v]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-v") === v));
      });
    });
    document.querySelectorAll(".chips button[data-q]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(S.answers[b.getAttribute("data-q")] === b.getAttribute("data-o")));
    });
    var box = $("p-msg");
    if (!box.hidden) box.value = message();
  }

  var toastTimer;
  function toast(text) {
    var t = $("p-toast");
    t.textContent = text; t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove("show"); }, 4200);
  }

  function copy(text) {
    var box = $("p-msg");
    box.hidden = false; box.value = text;
    function done(ok) {
      toast(ok ? "內容已複製，貼到 " + D.via + " 傳給 " + D.by + " 就好。" : "請長按下面這段文字複製，貼到 " + D.via + " 傳給 " + D.by + "。");
    }
    function legacy() {
      try { box.focus(); box.select(); done(document.execCommand("copy")); } catch (e) { done(false); }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { done(true); }, legacy);
    else legacy();
  }

  // 點圖放大：把畫面放大到最寬 760px 看（手機上可左右滑）
  var zoom = $("p-zoom");
  function unzoom() { zoom.hidden = true; document.body.style.overflow = ""; }
  zoom.addEventListener("click", unzoom);
  document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && !zoom.hidden) unzoom(); });

  document.addEventListener("click", function (ev) {
    var im = ev.target.closest ? ev.target.closest(".screen img") : null;
    if (im) {
      var z = zoom.querySelector("img");
      z.src = im.src; z.alt = im.alt;
      z.style.width = Math.min(im.naturalWidth, 760) + "px";
      zoom.hidden = false; zoom.scrollTop = 0; zoom.scrollLeft = 0; document.body.style.overflow = "hidden";
      return;
    }
    var b = ev.target.closest ? ev.target.closest("button") : null;
    if (!b || zoom.contains(b)) return;
    if (b.hasAttribute("data-v")) {
      var id = b.closest("li").getAttribute("data-id"), v = b.getAttribute("data-v");
      if (S.items[id] === v) delete S.items[id]; else S.items[id] = v;
    } else if (b.hasAttribute("data-q")) {
      var q = b.getAttribute("data-q"), o = b.getAttribute("data-o");
      if (S.answers[q] === o) delete S.answers[q]; else S.answers[q] = o;
    } else if (b.id === "p-reset") {
      S.items = {};
    } else if (b.id === "p-send") {
      var text = message();
      if (navigator.share) {
        navigator.share({ text: text }).catch(function (e) { if (!e || e.name !== "AbortError") copy(text); });
      } else copy(text);
      return;
    } else return;
    save(); render();
  });
  $("p-note").value = S.note;
  $("p-note").addEventListener("input", function () { S.note = this.value; save(); render(); });

  // 上方進度列：捲到哪一章就亮哪一章
  var links = [].slice.call(document.querySelectorAll("#p-nav a[data-ch]"));
  function mark(n) { links.forEach(function (a) { a.classList.toggle("on", a.getAttribute("data-ch") === String(n)); }); }
  if ("IntersectionObserver" in window) {
    var seen = {};
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { seen[e.target.id] = e.isIntersecting; });
      for (var i = 1; i <= links.length; i++) if (seen["ch" + i]) { mark(i); break; }
    }, { rootMargin: "-45% 0px -50% 0px" });
    document.querySelectorAll("section.ch").forEach(function (s) { io.observe(s); });
  }
  if (changed().length) document.querySelector("details.items").open = true;   // 上次改過的，回來時直接看得到

  render();
  window.__proposal = { message: message, state: S };
})();
