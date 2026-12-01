/* Mammalia — motion layer. Vanilla, ~2.5 KB, no dependencies.
   Restraint rules: nothing longer than 700 ms, nothing bounces, nothing loops,
   and everything collapses to zero when the visitor asks for reduced motion. */
(function () {
  "use strict";

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce) {
    document.documentElement.classList.add("no-motion");
    document.querySelectorAll("[data-reveal]").forEach(function (el) {
      el.classList.add("is-in");
    });
    return;
  }

  var EASE = "cubic-bezier(.22,.61,.36,1)";

  /* ---- 1. reveal on load (hero) and on scroll (the rest) ---- */

  function show(el, delay) {
    el.style.transitionDelay = (delay || 0) + "ms";
    el.classList.add("is-in");
  }

  var hero = Array.prototype.slice.call(document.querySelectorAll("[data-hero] [data-reveal]"));
  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      hero.forEach(function (el, i) { show(el, 90 * i); });
    });
  });

  var rest = document.querySelectorAll("[data-reveal]:not([data-hero] [data-reveal])");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        show(e.target, 0);
        io.unobserve(e.target);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.12 });
    rest.forEach(function (el) { io.observe(el); });
  } else {
    rest.forEach(function (el) { el.classList.add("is-in"); });
  }

  /* ---- 2. the three figures count up once ---- */

  var counters = document.querySelectorAll("[data-count]");
  if (counters.length && "IntersectionObserver" in window) {
    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var el = e.target;
        var target = parseInt(el.getAttribute("data-count"), 10) || 0;
        var start = performance.now();
        var dur = 700;
        function frame(now) {
          var t = Math.min(1, (now - start) / dur);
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

  /* ---- 3. a whisper of parallax on the plate ---- */

  var plate = document.querySelector(".plate-art");
  var wide = window.matchMedia("(min-width: 1000px)");
  if (plate && wide.matches) {
    var ticking = false;
    window.addEventListener("scroll", function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        var y = Math.min(window.scrollY, 600);
        plate.style.transform = "translate3d(0," + (y * -0.05).toFixed(1) + "px,0)";
        ticking = false;
      });
    }, { passive: true });
  }

  /* ---- 4. synonyms open like a drawer, not a pop ---- */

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
        var h = panel.scrollHeight;
        anim = panel.animate(
          [{ height: "0px", opacity: 0 }, { height: h + "px", opacity: 1 }],
          { duration: 240, easing: EASE }
        );
      } else {
        var h2 = panel.scrollHeight;
        panel.style.display = "grid";
        anim = panel.animate(
          [{ height: h2 + "px", opacity: 1 }, { height: "0px", opacity: 0 }],
          { duration: 180, easing: EASE }
        );
        anim.onfinish = function () { d.open = false; panel.style.display = ""; anim = null; };
      }
    });
  });

  /* ---- safety net: never leave content hidden if something above throws ---- */

  setTimeout(function () {
    document.querySelectorAll("[data-reveal]:not(.is-in)").forEach(function (el) {
      el.classList.add("is-in");
    });
  }, 1500);
})();
