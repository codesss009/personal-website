/* Progressive enhancement for sar.ath
 * Zero dependencies. Safe when disabled: all content remains visible and styled.
 */
(function () {
    "use strict";

    var docEl = document.documentElement;
    var prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* 1. Scrolled pill-nav state */
    var pillNav = document.querySelector(".pill-nav");
    var progressBar = null;
    var article = document.querySelector("article.post-content");

    if (article) {
        progressBar = document.createElement("div");
        progressBar.className = "reading-progress";
        progressBar.setAttribute("aria-hidden", "true");
        document.body.appendChild(progressBar);
    }

    var ticking = false;
    function updateScrollUI() {
        var scrollY = window.scrollY || window.pageYOffset || 0;

        if (pillNav) {
            if (scrollY > 36) {
                pillNav.classList.add("is-scrolled");
            } else {
                pillNav.classList.remove("is-scrolled");
            }
        }

        if (progressBar && article) {
            var rect = article.getBoundingClientRect();
            var viewportH = window.innerHeight || docEl.clientHeight;
            var total = rect.height - viewportH * 0.65;
            var clamped = 0;
            if (scrollY > 2) {
                var progress = total > 0 ? (0 - rect.top + viewportH * 0.15) / total : 1;
                clamped = Math.max(0, Math.min(1, progress));
            }
            progressBar.style.transform = "scaleX(" + clamped.toFixed(4) + ")";
        }

        ticking = false;
    }

    function requestScrollUpdate() {
        if (!ticking) {
            ticking = true;
            window.requestAnimationFrame(updateScrollUI);
        }
    }

    if (pillNav || progressBar) {
        window.addEventListener("scroll", requestScrollUpdate, { passive: true });
        window.addEventListener("resize", requestScrollUpdate, { passive: true });
        updateScrollUI();
    }

    /* 2. Scroll-reveal choreography */
    var revealEls = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
    if (revealEls.length > 0 && !prefersReducedMotion && "IntersectionObserver" in window) {
        docEl.classList.add("js");

        var viewportHeight = window.innerHeight || docEl.clientHeight;
        var observer = new IntersectionObserver(
            function (entries, obs) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("is-visible");
                        obs.unobserve(entry.target);
                    }
                });
            },
            { rootMargin: "0px 0px -6% 0px", threshold: 0.04 }
        );

        revealEls.forEach(function (el, idx) {
            var rect = el.getBoundingClientRect();
            if (rect.top < viewportHeight * 0.94) {
                el.classList.add("is-visible");
            } else {
                var stagger = Math.min(idx % 4, 3) * 55;
                el.style.setProperty("--reveal-delay", stagger + "ms");
                observer.observe(el);
            }
        });
    } else {
        revealEls.forEach(function (el) {
            el.classList.add("is-visible");
        });
    }

    /* 3. Copy-code buttons for blog code blocks */
    function fallbackCopy(text) {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.top = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try {
            ok = document.execCommand("copy");
        } catch (err) {
            ok = false;
        }
        document.body.removeChild(ta);
        return ok;
    }

    var codeBlocks = document.querySelectorAll(".code-block");
    codeBlocks.forEach(function (block) {
        var codeEl = block.querySelector("pre code");
        if (!codeEl) return;

        var header = block.querySelector(".code-header");
        if (!header) {
            header = document.createElement("div");
            header.className = "code-header code-header-minimal";
            block.insertBefore(header, block.firstChild);
        }

        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "copy-btn";
        btn.textContent = "Copy";
        btn.setAttribute("aria-label", "Copy code to clipboard");
        btn.setAttribute("aria-live", "polite");

        var resetTimer = null;
        function markCopied() {
            btn.textContent = "Copied";
            btn.classList.add("is-copied");
            if (resetTimer) window.clearTimeout(resetTimer);
            resetTimer = window.setTimeout(function () {
                btn.textContent = "Copy";
                btn.classList.remove("is-copied");
            }, 1800);
        }

        btn.addEventListener("click", function () {
            var text = codeEl.textContent || "";
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(text).then(markCopied, function () {
                    if (fallbackCopy(text)) markCopied();
                });
            } else if (fallbackCopy(text)) {
                markCopied();
            }
        });

        header.appendChild(btn);
    });
})();
