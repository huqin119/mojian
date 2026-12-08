/* 墨间 MOJIAN — 全站交互
   主题切换 / 星空背景 / 文章筛选 / 阅读进度 / 目录高亮 */

(function () {
  "use strict";

  var root = document.documentElement;
  var THEMES = ["tech", "ink", "min"];
  var THEME_META = {
    tech: { color: "#070b14", label: "科技风" },
    ink: { color: "#f1e9da", label: "古风" },
    min: { color: "#f7f6f3", label: "简约风" },
  };
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var toastTimer = 0;

  /* ---------- 主题 ---------- */
  function currentTheme() {
    var t = root.getAttribute("data-theme");
    return THEMES.indexOf(t) > -1 ? t : "tech";
  }

  function applyTheme(theme, persist) {
    if (THEMES.indexOf(theme) < 0) theme = "tech";
    root.setAttribute("data-theme", theme);
    if (persist) {
      try {
        localStorage.setItem("mojian-theme", theme);
      } catch (err) {
        /* ignore */
      }
    }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", THEME_META[theme].color);
    document.querySelectorAll("[data-set-theme]").forEach(function (btn) {
      var on = btn.getAttribute("data-set-theme") === theme;
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function setTheme(theme) {
    applyTheme(theme, true);
  }

  document.querySelectorAll("[data-set-theme]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      setTheme(btn.getAttribute("data-set-theme"));
    });
  });

  var queryTheme = new URLSearchParams(window.location.search).get("theme");
  applyTheme(queryTheme && THEMES.indexOf(queryTheme) > -1 ? queryTheme : currentTheme(), !!queryTheme);

  document.addEventListener("keydown", function (event) {
    var tag = (event.target.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || event.target.isContentEditable) return;
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === "t" || event.key === "T") {
      var next = THEMES[(THEMES.indexOf(currentTheme()) + 1) % THEMES.length];
      setTheme(next);
      showToast("已切换 · " + THEME_META[next].label);
    }
  });

  /* ---------- 提示 ---------- */
  function showToast(message) {
    var el = document.getElementById("toast");
    if (!el) return;
    el.textContent = message;
    el.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      el.classList.remove("show");
    }, 2200);
  }

  /* ---------- 顶栏 ---------- */
  var header = document.querySelector("[data-header]");
  var navToggle = document.getElementById("navToggle");
  var mainNav = document.getElementById("mainNav");

  function onScroll() {
    if (!header) return;
    header.classList.toggle("scrolled", window.scrollY > 18);
    var top = document.getElementById("toTop");
    if (top) top.classList.toggle("show", window.scrollY > 640);
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  if (navToggle && header && mainNav) {
    navToggle.addEventListener("click", function () {
      var open = !header.classList.contains("nav-open");
      header.classList.toggle("nav-open", open);
      navToggle.setAttribute("aria-expanded", open ? "true" : "false");
      navToggle.setAttribute("aria-label", open ? "关闭菜单" : "打开菜单");
    });

    mainNav.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        header.classList.remove("nav-open");
        navToggle.setAttribute("aria-expanded", "false");
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && header.classList.contains("nav-open")) {
        header.classList.remove("nav-open");
        navToggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  var toTop = document.getElementById("toTop");
  if (toTop) {
    toTop.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
    });
  }

  /* ---------- 滚动入场 ---------- */
  var revealEls = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealEls.forEach(function (el) {
      el.classList.add("in");
    });
  } else {
    var revealObserver = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            revealObserver.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -6% 0px" }
    );
    revealEls.forEach(function (el) {
      revealObserver.observe(el);
    });
  }

  /* ---------- 光标光晕 ---------- */
  var glow = document.getElementById("cursorGlow");
  if (glow && window.matchMedia("(pointer: fine)").matches && !reduceMotion) {
    var glowX = -1000;
    var glowY = -1000;
    var glowRaf = 0;
    window.addEventListener(
      "pointermove",
      function (event) {
        glowX = event.clientX;
        glowY = event.clientY;
        if (!glowRaf) {
          glowRaf = window.requestAnimationFrame(function () {
            glow.style.transform = "translate3d(" + glowX + "px," + glowY + "px,0)";
            glowRaf = 0;
          });
        }
      },
      { passive: true }
    );
  }

  /* ---------- 星空 ---------- */
  var canvas = document.getElementById("stars");
  if (canvas && canvas.getContext) {
    var ctx = canvas.getContext("2d");
    var stars = [];
    var width = 0;
    var height = 0;
    var dpr = 1;
    var mouse = { x: -9999, y: -9999 };
    var rafId = 0;

    function resizeCanvas() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = width + "px";
      canvas.style.height = height + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      buildStars();
    }

    function buildStars() {
      var count = Math.max(36, Math.min(90, Math.round((width * height) / 22000)));
      stars = [];
      for (var i = 0; i < count; i++) {
        stars.push({
          x: Math.random() * width,
          y: Math.random() * height,
          vx: (Math.random() - 0.5) * 0.18,
          vy: (Math.random() - 0.5) * 0.18,
          r: Math.random() * 1.4 + 0.4,
          a: Math.random() * 0.5 + 0.2,
          tw: Math.random() * Math.PI * 2,
        });
      }
    }

    function draw() {
      rafId = 0;
      if (currentTheme() !== "tech" || document.hidden) return;
      ctx.clearRect(0, 0, width, height);
      ctx.globalCompositeOperation = "lighter";

      for (var i = 0; i < stars.length; i++) {
        var s = stars[i];
        s.x += s.vx;
        s.y += s.vy;
        s.tw += 0.01;
        if (s.x < -10) s.x = width + 10;
        if (s.x > width + 10) s.x = -10;
        if (s.y < -10) s.y = height + 10;
        if (s.y > height + 10) s.y = -10;

        var alpha = s.a + Math.sin(s.tw) * 0.12;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(150, 225, 255, " + Math.max(0.05, alpha) + ")";
        ctx.fill();

        for (var j = i + 1; j < stars.length; j++) {
          var o = stars[j];
          var dx = s.x - o.x;
          var dy = s.y - o.y;
          var dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < 118) {
            ctx.beginPath();
            ctx.moveTo(s.x, s.y);
            ctx.lineTo(o.x, o.y);
            ctx.strokeStyle = "rgba(90, 200, 255, " + (0.1 * (1 - dist / 118)).toFixed(3) + ")";
            ctx.lineWidth = 0.6;
            ctx.stroke();
          }
        }

        var mdx = s.x - mouse.x;
        var mdy = s.y - mouse.y;
        var mdist = Math.sqrt(mdx * mdx + mdy * mdy);
        if (mdist < 170) {
          ctx.beginPath();
          ctx.moveTo(s.x, s.y);
          ctx.lineTo(mouse.x, mouse.y);
          ctx.strokeStyle = "rgba(63, 224, 255, " + (0.22 * (1 - mdist / 170)).toFixed(3) + ")";
          ctx.lineWidth = 0.7;
          ctx.stroke();
        }
      }
      ctx.globalCompositeOperation = "source-over";
    }

    function loop() {
      draw();
      rafId = window.requestAnimationFrame(loop);
    }

    window.addEventListener("resize", resizeCanvas, { passive: true });
    window.addEventListener(
      "pointermove",
      function (event) {
        mouse.x = event.clientX;
        mouse.y = event.clientY;
      },
      { passive: true }
    );
    window.addEventListener("pointerleave", function () {
      mouse.x = -9999;
      mouse.y = -9999;
    });

    resizeCanvas();
    if (!reduceMotion && currentTheme() === "tech") {
      loop();
    }

    var lastTheme = currentTheme();
    new MutationObserver(function () {
      var now = currentTheme();
      if (now === "tech" && lastTheme !== "tech" && !reduceMotion) {
        if (!rafId) loop();
      }
      lastTheme = now;
    }).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
  }

  /* ---------- 文章筛选 ---------- */
  var grid = document.getElementById("postGrid");
  if (grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".post-card"));
    var search = document.getElementById("searchInput");
    var countEl = document.getElementById("resultCount");
    var emptyEl = document.getElementById("emptyState");
    var tagButtons = Array.prototype.slice.call(document.querySelectorAll(".tag-btn"));
    var activeTag = "全部";

    var initialTag = new URLSearchParams(window.location.search).get("tag");
    if (initialTag) {
      tagButtons.forEach(function (btn) {
        if (btn.getAttribute("data-tag") === initialTag) {
          activeTag = initialTag;
          tagButtons.forEach(function (other) {
            other.classList.toggle("active", other === btn);
          });
        }
      });
    }

    function applyFilter() {
      var q = search ? search.value.trim().toLowerCase() : "";
      var visible = 0;
      cards.forEach(function (card) {
        var title = (card.getAttribute("data-title") || "").toLowerCase();
        var excerpt = (card.getAttribute("data-excerpt") || "").toLowerCase();
        var tags = (card.getAttribute("data-tags") || "").split("|");
        var tagOk = activeTag === "全部" || tags.indexOf(activeTag) > -1;
        var textOk = !q || title.indexOf(q) > -1 || excerpt.indexOf(q) > -1 || tags.join(" ").toLowerCase().indexOf(q) > -1;
        var show = tagOk && textOk;
        card.hidden = !show;
        if (show) visible++;
      });
      if (countEl) countEl.textContent = String(visible).padStart(2, "0");
      if (emptyEl) emptyEl.hidden = visible !== 0;
    }

    tagButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeTag = btn.getAttribute("data-tag") || "全部";
        tagButtons.forEach(function (other) {
          other.classList.toggle("active", other === btn);
        });
        applyFilter();
      });
    });

    if (search) {
      search.addEventListener("input", applyFilter);
      document.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
          event.preventDefault();
          search.focus();
          search.select();
        }
      });
    }

    var reset = document.getElementById("resetFilter");
    if (reset) {
      reset.addEventListener("click", function () {
        activeTag = "全部";
        if (search) search.value = "";
        tagButtons.forEach(function (btn) {
          btn.classList.toggle("active", btn.getAttribute("data-tag") === "全部");
        });
        applyFilter();
      });
    }

    applyFilter();
  }

  /* ---------- 阅读进度 ---------- */
  var article = document.querySelector(".post-page");
  var readingBar = document.getElementById("readingBar");

  function updateProgress() {
    if (!article || !readingBar) return;
    var rect = article.getBoundingClientRect();
    var total = article.offsetHeight - window.innerHeight;
    var scrolled = -rect.top;
    var ratio = total > 0 ? scrolled / total : 0;
    ratio = Math.max(0, Math.min(1, ratio));
    readingBar.style.width = (ratio * 100).toFixed(2) + "%";
  }

  if (article && readingBar) {
    window.addEventListener("scroll", updateProgress, { passive: true });
    window.addEventListener("resize", updateProgress, { passive: true });
    updateProgress();
  }

  /* ---------- 目录高亮 ---------- */
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll(".toc ol a[href^='#']"));
  if (tocLinks.length) {
    var tocItems = tocLinks
      .map(function (link) {
        var heading = document.getElementById(link.getAttribute("href").slice(1));
        return heading ? { link: link, el: heading } : null;
      })
      .filter(Boolean);
    var tocTick = false;

    function updateToc() {
      tocTick = false;
      if (!tocItems.length) return;
      var active = tocItems[0];
      var threshold = Math.min(180, window.innerHeight * 0.22);
      tocItems.forEach(function (item) {
        if (item.el.getBoundingClientRect().top <= threshold) active = item;
      });
      tocLinks.forEach(function (link) {
        link.classList.toggle("active", link === active.link);
      });
    }

    window.addEventListener(
      "scroll",
      function () {
        if (!tocTick) {
          tocTick = true;
          window.requestAnimationFrame(updateToc);
        }
      },
      { passive: true }
    );
    window.addEventListener("resize", updateToc, { passive: true });
    updateToc();
  }

  /* ---------- 复制链接 ---------- */
  document.querySelectorAll("[data-copy-link]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = window.location.href;
      function done() {
        showToast("链接已复制");
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () {
          fallbackCopy(text) ? done() : showToast("复制失败，请手动复制地址栏");
        });
      } else {
        fallbackCopy(text) ? done() : showToast("复制失败，请手动复制地址栏");
      }
    });
  });

  function fallbackCopy(text) {
    try {
      var input = document.createElement("textarea");
      input.value = text;
      input.setAttribute("readonly", "");
      input.style.position = "fixed";
      input.style.left = "-9999px";
      document.body.appendChild(input);
      input.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(input);
      return ok;
    } catch (err) {
      return false;
    }
  }
})();
