/* Mammalia — motion (v4). Vanilla, ~2.4 KB.
   The opening is a photograph that settles, then a label that arrives late.
   Scrolling pushes the image away and slides the record up over it. */
(function () {
  "use strict";

  var world = document.querySelector(".world");
  var img = document.querySelector(".world-img");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- arrival ---- */

  function settle() {
    if (!world) return;
    world.classList.add("ready");
    setTimeout(function () { world.classList.add("labelled"); }, 900);
  }

  if (reduce) {
    if (world) world.classList.add("ready", "labelled");
    document.querySelectorAll(".rise").forEach(function (el) { el.classList.add("in"); });
  } else if (img && img.complete) {
    requestAnimationFrame(function () { requestAnimationFrame(settle); });
  } else if (img) {
    img.addEventListener("load", function () {
      requestAnimationFrame(function () { requestAnimationFrame(settle); });
    }, { once: true });
    setTimeout(settle, 1600); // slow network: start anyway
  } else {
    settle();
  }

  /* ---- scroll: the image recedes, the record comes up ---- */

  if (img && !reduce) {
    var ticking = false;
    var apply = function () {
      var h = window.innerHeight || 800;
      var p = Math.min(1, window.scrollY / h);
      img.style.transform = "scale(" + (1 + p * 0.16).toFixed(3) + ") translate3d(0," +
        (p * -2.2).toFixed(2) + "%, 0)";
      img.style.filter = "brightness(" + (1 - p * 0.38).toFixed(2) + ") saturate(" +
        (1 - p * 0.1).toFixed(2) + ")";
      ticking = false;
    };
    window.addEventListener("scroll", function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(apply);
    }, { passive: true });
    apply();
  }


  /* ---- homepage carousel: the world turns ---- */

  var slidesBox = document.querySelector("[data-carousel]");
  if (slidesBox && !reduce) {
    var slides = Array.prototype.slice.call(slidesBox.querySelectorAll(".slide"));
    var taxon = document.querySelector("[data-slide-taxon]");
    var labels = [
      "Indomalaya \u00b7 Felidae",
      "Nearctic \u00b7 Bovidae",
      "Marine \u00b7 Balaenopteridae",
      "Palearctic \u00b7 Ursidae"
    ];
    var idx = 0, timer = null;

    // lazily fetch the other three once the page is up
    function warm() {
      slides.forEach(function (s) {
        var im = s.querySelector("img[data-src]");
        if (im && !im.src) { im.src = im.getAttribute("data-src"); }
      });
    }
    if (window.requestIdleCallback) requestIdleCallback(warm, { timeout: 3000 });
    else setTimeout(warm, 1800);

    function step() {
      slides[idx].classList.remove("is-on");
      idx = (idx + 1) % slides.length;
      slides[idx].classList.add("is-on");
      if (taxon && labels[idx]) taxon.textContent = labels[idx];
    }
    function start() {
      if (timer || document.hidden) return;
      timer = setInterval(step, 7000);
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    start();
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) stop(); else start();
    });
  }


  /* ---- horizontal strip: wheel, drag, arrows ---- */

  var strip = document.querySelector(".realm-strip");
  if (strip) {
    var btnPrev = document.querySelector('[data-strip="prev"]');
    var btnNext = document.querySelector('[data-strip="next"]');

    function limits() {
      var max = strip.scrollWidth - strip.clientWidth;
      if (btnPrev) btnPrev.disabled = strip.scrollLeft <= 2;
      if (btnNext) btnNext.disabled = strip.scrollLeft >= max - 2;
    }
    function stepWidth() {
      var card = strip.querySelector(".realm-card");
      return card ? card.getBoundingClientRect().width + 14 : 300;
    }
    limits();
    strip.addEventListener("scroll", limits, { passive: true });
    window.addEventListener("resize", limits);
    if (btnPrev) btnPrev.addEventListener("click", function () {
      strip.scrollBy({ left: -stepWidth(), behavior: "smooth" });
    });
    if (btnNext) btnNext.addEventListener("click", function () {
      strip.scrollBy({ left: stepWidth(), behavior: "smooth" });
    });

    // vertical wheel over the strip pushes it sideways, then releases the page
    strip.addEventListener("wheel", function (e) {
      if (Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
      var max = strip.scrollWidth - strip.clientWidth;
      if (max <= 0) return;
      var atStart = strip.scrollLeft <= 0;
      var atEnd = strip.scrollLeft >= max - 1;
      if ((e.deltaY > 0 && atEnd) || (e.deltaY < 0 && atStart)) return;
      e.preventDefault();
      // let the wheel move freely: snap only after the gesture stops
      strip.classList.add("is-dragging");
      clearTimeout(strip._snapBack);
      strip._snapBack = setTimeout(function () {
        strip.classList.remove("is-dragging");
        limits();
      }, 200);
      strip.scrollLeft += e.deltaY;
    }, { passive: false });

    // drag with a mouse
    var down = false, moved = false, startX = 0, startLeft = 0;
    strip.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse") return;
      down = true; moved = false; startX = e.clientX; startLeft = strip.scrollLeft;
    });
    window.addEventListener("pointermove", function (e) {
      if (!down) return;
      var dx = e.clientX - startX;
      if (Math.abs(dx) > 6) { moved = true; strip.classList.add("is-dragging"); }
      if (moved) strip.scrollLeft = startLeft - dx;
    });
    window.addEventListener("pointerup", function () {
      if (!down) return;
      down = false;
      if (moved) strip.classList.remove("is-dragging");
      setTimeout(limits, 60);
    });
    strip.addEventListener("click", function (e) {
      if (moved) { e.preventDefault(); moved = false; }
    }, true);
  }


  /* ---- share card: drawn in the browser, never uploaded ---- */

  var shareOpenBtn = document.querySelector("[data-share-open]");
  var shareModal = document.querySelector(".share-modal");
  if (shareOpenBtn && shareModal) {
    var canvas = shareModal.querySelector("[data-share-canvas]");
    var ctx = canvas.getContext("2d");
    var FORMATS = { wide: [1200, 628], tall: [1000, 1500] };
    var current = "wide";
    var blob = null;
    var photo = new Image();
    var photoReady = false;
    /* cut-outs will come from img.worldmammals.com: without CORS the canvas taints */
    photo.crossOrigin = "anonymous";
    photo.src = (window.PHOTO_BASE || "img/") + "tiger-1920.jpg";
    photo.onload = function () { photoReady = true; if (shareModal && !shareModal.hidden) draw(); };

    var CARD = {
      brand: "World Mammals",
      taxon: "FELIDAE \u00b7 PANTHERA",
      name: "Tiger",
      binomial: "Panthera tigris",
      meta: "ENDANGERED \u00b7 14 COUNTRIES \u00b7 INDOMALAYA & PALEARCTIC",
      credit: "Photograph Gurung pratap \u00b7 CC BY-SA 4.0",
      page: "https://worldmammals.com/species/panthera-tigris.html",
      code: "worldmammals.com \u00b7 World Atlas \u00b7 2026"
    };

    /* the credit has to travel with the image, not stay on the page */
    function creditLine() {
      return CARD.name + " (" + CARD.binomial + ") \u2014 World Mammals \u00b7 "
        + CARD.credit + " \u00b7 " + CARD.page;
    }

    function spaced(px) {
      try { ctx.letterSpacing = px + "px"; } catch (e) { /* older engines */ }
    }

    function draw() {
      var dim = FORMATS[current], W = dim[0], H = dim[1];
      canvas.width = W; canvas.height = H;
      var portrait = H / W > 1.2;
      var s = portrait ? 0.95 : W / 1200;
      var pad = portrait ? 56 : 64 * s;
      ctx.clearRect(0, 0, W, H);
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";

      function paintPhoto(w, h, bias) {
        var r = Math.max(w / photo.naturalWidth, h / photo.naturalHeight);
        var dw = photo.naturalWidth * r, dh = photo.naturalHeight * r;
        ctx.drawImage(photo, (w - dw) / 2, (h - dh) * bias, dw, dh);
      }
      function brand(y) {
        spaced(0);
        ctx.font = "500 " + (26 * s) + "px Fraunces, Georgia, serif";
        ctx.fillStyle = "#f4f0e6";
        ctx.fillText(CARD.brand, pad, y);
        var w = ctx.measureText(CARD.brand).width;
        ctx.fillStyle = "#cfae74";
        ctx.fillText(".", pad + w + 1, y);
      }
      function kicker(x, y, size, colour) {
        spaced(3 * s);
        ctx.font = "600 " + size + "px \"Inter Tight\", system-ui, sans-serif";
        ctx.fillStyle = colour;
        ctx.fillText(CARD.taxon, x, y);
        spaced(0);
      }

      if (!photoReady) {
        ctx.fillStyle = "#16241b"; ctx.fillRect(0, 0, W, H);
      }

      if (portrait) {
        /* ---- story: photograph up top, type on a solid foot ---- */
        var photoH = H * 0.62;
        if (photoReady) {
          ctx.save();
          ctx.beginPath(); ctx.rect(0, 0, W, photoH); ctx.clip();
          paintPhoto(W, photoH, 0.42);
          ctx.restore();
        }
        var shade = ctx.createLinearGradient(0, 0, 0, photoH * 0.5);
        shade.addColorStop(0, "rgba(6,10,7,.75)");
        shade.addColorStop(1, "rgba(6,10,7,0)");
        ctx.fillStyle = shade; ctx.fillRect(0, 0, W, photoH * 0.5);

        ctx.fillStyle = "#0d120d";
        ctx.fillRect(0, photoH - 1, W, H - photoH + 1);

        brand(70 + 22);

        var y0 = photoH + (H - photoH - 330 * s) / 2;
        kicker(pad, y0, 16 * s, "#cfae74");

        ctx.font = "300 " + (118 * s) + "px Fraunces, Georgia, serif";
        ctx.fillStyle = "#fbf8f1";
        ctx.fillText(CARD.name, pad, y0 + 120 * s);

        ctx.font = "italic 300 " + (36 * s) + "px Fraunces, Georgia, serif";
        ctx.fillStyle = "#ded9c9";
        ctx.fillText(CARD.binomial, pad, y0 + 216 * s);

        spaced(2.4 * s);
        ctx.font = "600 " + (17 * s) + "px \"Inter Tight\", system-ui, sans-serif";
        ctx.fillStyle = "#cfcbba";
        ctx.fillText(CARD.meta, pad, y0 + 272 * s);
        spaced(0);

        spaced(2 * s);
        ctx.font = "500 " + (13 * s) + "px \"Inter Tight\", system-ui, sans-serif";
        ctx.fillStyle = "#8f8d7f";
        ctx.fillText(CARD.credit, pad, y0 + 330 * s);
        spaced(0);

        spaced(1.6 * s);
        ctx.textAlign = "right";
        ctx.font = "500 " + (11 * s) + "px \"Inter Tight\", system-ui, sans-serif";
        ctx.fillStyle = "#8f8d7f";
        ctx.fillText(CARD.code, W - pad, y0 + 330 * s);
        ctx.textAlign = "left";
        spaced(0);
        return;
      }

      /* ---- wide: photograph full bleed, type on a scrim ---- */
      if (photoReady) paintPhoto(W, H, 0.38);

      var g = ctx.createLinearGradient(0, H * 0.10, 0, H);
      g.addColorStop(0, "rgba(6,10,7,0)");
      g.addColorStop(0.38, "rgba(6,10,7,.66)");
      g.addColorStop(1, "rgba(6,10,7,.97)");
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

      var r2 = ctx.createRadialGradient(W * 0.02, H * 1.0, 0, W * 0.02, H * 1.0, H * 1.05);
      r2.addColorStop(0, "rgba(6,10,7,.94)");
      r2.addColorStop(1, "rgba(6,10,7,0)");
      ctx.fillStyle = r2; ctx.fillRect(0, 0, W, H);

      brand(64 * s + 22 * s);

      var baseY = H - 52 * s;

      spaced(2.2 * s);
      ctx.font = "500 " + (13 * s) + "px \"Inter Tight\", system-ui, sans-serif";
      ctx.fillStyle = "#a8a596";
      ctx.fillText(CARD.credit, pad, baseY);
      spaced(0);

      spaced(2.4 * s);
      ctx.font = "600 " + (16 * s) + "px \"Inter Tight\", system-ui, sans-serif";
      ctx.fillStyle = "#d3cfbe";
      ctx.fillText(CARD.meta, pad, baseY - 36 * s);
      spaced(0);

      ctx.font = "italic 300 " + (31 * s) + "px Fraunces, Georgia, serif";
      ctx.fillStyle = "#ded9c9";
      ctx.fillText(CARD.binomial, pad, baseY - 82 * s);

      ctx.font = "300 " + (96 * s) + "px Fraunces, Georgia, serif";
      ctx.fillStyle = "#fbf8f1";
      ctx.fillText(CARD.name, pad, baseY - 168 * s);

      kicker(pad, baseY - 246 * s, 15 * s, "#cfae74");

      ctx.fillStyle = "#cfae74";
      ctx.fillRect(pad, baseY - 266 * s, 46 * s, 1 * s);

      spaced(1.6 * s);
      ctx.textAlign = "right";
      ctx.font = "500 " + (11 * s) + "px \"Inter Tight\", system-ui, sans-serif";
      ctx.fillStyle = "#8f8d7f";
      ctx.fillText(CARD.code, W - pad, H - 26 * s);
      ctx.textAlign = "left";
      spaced(0);
    }

    function toBlob(done) {
      canvas.toBlob(function (b) { blob = b; done && done(b); }, "image/png");
    }

    function openShare() {
      shareModal.hidden = false;
      shareModal.setAttribute("aria-hidden", "false");
      document.body.style.overflow = "hidden";
      render();
      shareModal.querySelector("[data-share-close]").focus();
      if (navigator.canShare && window.File) {
        var n = shareModal.querySelector("[data-share-native]");
        if (n) n.hidden = false;
      }
    }

    function closeShare() {
      shareModal.hidden = true;
      shareModal.setAttribute("aria-hidden", "true");
      document.body.style.overflow = "";
      shareOpenBtn.focus();
    }

    function render() {
      var paint = function () { draw(); toBlob(); };
      if (document.fonts && document.fonts.ready) {
        Promise.all([
          document.fonts.load('300 78px Fraunces'),
          document.fonts.load('italic 300 26px Fraunces'),
          document.fonts.load('600 13px "Inter Tight"')
        ]).then(paint).catch(paint);
      } else { paint(); }
    }

    shareOpenBtn.addEventListener("click", openShare);
    shareModal.addEventListener("click", function (e) {
      if (e.target === shareModal) closeShare();
    });
    shareModal.querySelector("[data-share-close]").addEventListener("click", closeShare);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !shareModal.hidden) closeShare();
    });

    shareModal.querySelectorAll("[data-share-format]").forEach(function (b) {
      b.addEventListener("click", function () {
        current = b.getAttribute("data-share-format");
        shareModal.querySelectorAll("[data-share-format]").forEach(function (x) {
          x.classList.toggle("is-on", x === b);
        });
        render();
      });
    });

    shareModal.querySelector("[data-share-download]").addEventListener("click", function () {
      var go = function (b) {
        var a = document.createElement("a");
        a.href = URL.createObjectURL(b);
        a.download = "worldmammals-panthera-tigris-" + canvas.width + "x" + canvas.height + ".png";
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
      };
      if (blob) go(blob); else toBlob(go);
    });

    shareModal.querySelector("[data-share-copy]").addEventListener("click", function (e) {
      var btn = e.currentTarget;
      toBlob(function (b) {
        if (!navigator.clipboard || !window.ClipboardItem) {
          btn.textContent = "Not supported"; return;
        }
        navigator.clipboard.write([new ClipboardItem({
          "image/png": b,
          "text/plain": new Blob([creditLine()], { type: "text/plain" })
        })])
          .then(function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = "Copy"; }, 1800); })
          .catch(function () { btn.textContent = "Blocked"; setTimeout(function () { btn.textContent = "Copy"; }, 1800); });
      });
    });

    var nativeBtn = shareModal.querySelector("[data-share-native]");
    if (nativeBtn) nativeBtn.addEventListener("click", function () {
      toBlob(function (b) {
        var file = new File([b], "worldmammals-panthera-tigris.png", { type: "image/png" });
        if (navigator.canShare && navigator.canShare({ files: [file] })) {
          navigator.share({
            files: [file],
            title: "Tiger (Panthera tigris) \u2014 World Mammals",
            text: creditLine()
          });
        }
      });
    });
  }

  /* ---- reveal below the fold ---- */

  var rest = document.querySelectorAll(".rise");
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

  /* ---- synonyms ---- */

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

  /* ---- never leave the page blank ---- */

  setTimeout(function () {
    if (world) world.classList.add("ready", "labelled");
    document.querySelectorAll(".rise:not(.in)").forEach(function (el) { el.classList.add("in"); });
  }, 3000);
})();
