/* Mammalia — motion layer (v3). Vanilla, ~2 KB.
   One arrival sequence, one scroll reveal, one count-up. Nothing loops except
   the photograph's very slow settle, which ends where it started. */
(function () {
  "use strict";

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce) {
    document.querySelectorAll(".rise, .line, .cover-media").forEach(function (el) {
      el.classList.add("in");
    });
    return;
  }

  /* ---- arrival ---- */

  function settleCover() {
    var media = document.querySelector(".cover-media");
    if (media) media.classList.add("in");
  }

  window.addEventListener("load", settleCover, { once: true });
  setTimeout(settleCover, 900); // if the image is slow, start the zoom anyway

  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      var line = document.querySelector(".line");
      if (line) line.classList.add("in");
      document.querySelectorAll(".cover .rise").forEach(function (el, i) {
        setTimeout(function () { el.classList.add("in"); }, 260 + i * 110);
      });
    });
  });

  /* ---- scroll reveal ---- */

  var rest = document.querySelectorAll("main .rise, .pager.rise");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add("in");
        io.unobserve(e.target);
      });
    }, { rootMargin: "0px 0px -10% 0px", threshold: 0.1 });
    rest.forEach(function (el) { io.observe(el); });
  } else {
    rest.forEach(function (el) { el.classList.add("in"); });
  }

  /* ---- the three figures ---- */

  var counters = document.querySelectorAll("[data-count]");
  if (counters.length && "IntersectionObserver" in window) {
    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var el = e.target;
        var target = parseInt(el.getAttribute("data-count"), 10) || 0;
        var start = performance.now();
        function frame(now) {
          var t = Math.min(1, (now - start) / 800);
          var eased = 1 - Math.pow(1 - t, 3);
          el.textContent = Math.round(target * eased).toString();
          if (t < 1) requestAnimationFrame(frame);
          else el.textContent = target.toString();
        }
        requestAnimationFrame(frame);
        co.unobserve(el);
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { co.observe(el); });
  }

  /* ---- synonyms open like a drawer ---- */

  document.querySelectorAll("details.sub-syn").forEach(function (d) {
    var summary = d.querySelector("summary");
    var panel = d.querySelector("ul");
    if (!summary || !panel) return;
    var anim = null;
    summary.addEventListener("click", function (ev) {
      ev.preventDefault();
      if (anim) { anim.cancel(); anim = null; }
      if (!d.open) {
        d.open = true;
        anim = panel.animate(
          [{ height: "0px", opacity: 0 }, { height: panel.scrollHeight + "px", opacity: 1 }],
          { duration: 240, easing: "cubic-bezier(.22,.61,.36,1)" }
        );
      } else {
        var h = panel.scrollHeight;
        panel.style.display = "grid";
        anim = panel.animate(
          [{ height: h + "px", opacity: 1 }, { height: "0px", opacity: 0 }],
          { duration: 180, easing: "cubic-bezier(.22,.61,.36,1)" }
        );
        anim.onfinish = function () { d.open = false; panel.style.display = ""; anim = null; };
      }
    });
  });

  /* ---- safety net ---- */

  setTimeout(function () {
    document.querySelectorAll(".rise:not(.in), .line:not(.in)").forEach(function (el) {
      el.classList.add("in");
    });
  }, 2500);
})();
