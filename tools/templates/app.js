/* Turns pandoc's nested sections into concern cards with a dropdown each.
   Inlined at build time. Plain JavaScript, no network access, no dependencies.

   Pandoc output it expects (built with --section-divs):
     section.level2              area
       section.level3#id         concern
         section.level4#id       response (first <p> is the summary)
           section.level5        Supporting / Dissenting / Implementation
   URL fragment options:  #view=<name>&ws=<workshop code>                    */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  function each(list, fn) { Array.prototype.forEach.call(list, fn); }
  function children(el, selector) {
    return Array.prototype.filter.call(el.children, function (c) { return c.matches(selector); });
  }
  function child(el, selector) { return children(el, selector)[0] || null; }

  var meta = {};
  try { meta = JSON.parse(document.getElementById("policy-meta").textContent) || {}; } catch (e) { meta = {}; }
  var root = document.getElementById("policy");
  var params = new URLSearchParams(location.hash.replace(/^#/, ""));
  var viewName = params.get("view");
  var workshop = (params.get("ws") || "").trim();
  var setId = meta.setid || "set";
  var storageKey = "genai-policy:" + setId + (workshop ? ":" + workshop : "");
  var notices = [];

  var refsDiv = document.getElementById("refs");
  var refsSection = refsDiv ? refsDiv.closest("section") : null;

  /* ---- views: keep only the concerns a view lists ---- */
  if (viewName) {
    var ids = meta.views && meta.views[viewName];
    if (Array.isArray(ids)) {
      var keep = {};
      ids.forEach(function (id) { keep[String(id).trim()] = true; });
      each(root.querySelectorAll("section.level3"), function (c) { if (!keep[c.id]) c.remove(); });
      notices.push("View: " + viewName);
    } else {
      notices.push("Unknown view “" + viewName + "”: showing every concern");
    }
  }
  if (workshop) notices.push("Workshop: " + workshop);
  each(root.querySelectorAll("section.level2"), function (area) {
    if (area === refsSection) return;
    if (!area.querySelector("section.level3")) area.remove();
    else area.classList.add("area");
  });
  if (notices.length) {
    var info = document.getElementById("session-info");
    info.textContent = notices.join(" · ");
    info.hidden = false;
  }

  /* ---- saved choices, keyed by concern id -> response id ---- */
  function load() {
    try {
      var s = JSON.parse(localStorage.getItem(storageKey) || "{}");
      return s && s.choices ? s : { choices: {} };
    } catch (e) { return { choices: {} }; }
  }
  function save() { try { localStorage.setItem(storageKey, JSON.stringify(state)); } catch (e) { /* private mode */ } }
  var state = load();

  /* ---- per-response reference lists, copied from the full list ---- */
  function localiseRefs(resp) {
    if (!refsDiv) return;
    var keys = [], seen = {};
    each(resp.querySelectorAll(".citation[data-cites]"), function (span) {
      span.getAttribute("data-cites").split(/\s+/).forEach(function (k) {
        if (k && !seen[k]) { seen[k] = true; keys.push(k); }
      });
    });
    if (!keys.length) return;
    var box = document.createElement("div");
    box.className = "local-refs";
    var title = document.createElement("p");
    title.className = "local-refs-title";
    title.textContent = "References";
    box.appendChild(title);
    keys.forEach(function (k) {
      var entry = document.getElementById("ref-" + k);
      if (!entry) return;
      var copy = entry.cloneNode(true);
      copy.id = "ref-" + k + "--" + resp.id;
      box.appendChild(copy);
    });
    each(resp.querySelectorAll('a[href^="#ref-"]'), function (a) {
      var k = a.getAttribute("href").slice(5);
      if (seen[k]) a.setAttribute("href", "#ref-" + k + "--" + resp.id);
    });
    resp.appendChild(box);
  }

  /* ---- concern cards ---- */
  var concerns = Array.prototype.slice.call(root.querySelectorAll("section.level3"));
  concerns.forEach(function (c, i) {
    c.classList.add("concern");
    var h3 = child(c, "h3");
    c.dataset.title = h3 ? h3.textContent.trim() : c.id;
    if (h3) {
      var num = document.createElement("span");
      num.className = "num";
      num.setAttribute("aria-hidden", "true");
      num.textContent = String(i + 1);
      h3.insertBefore(num, h3.firstChild);
    }

    var responses = children(c, "section.level4");
    var sel = document.createElement("select");
    sel.id = "sel-" + c.id;
    sel.appendChild(new Option("— No position selected yet —", ""));
    responses.forEach(function (r) {
      r.classList.add("response");
      var h4 = child(r, "h4");
      r.dataset.label = h4 ? h4.textContent.trim() : r.id;
      children(r, "section.level5").forEach(function (p) {
        var h5 = child(p, "h5");
        p.classList.add("part", "part-" + (h5 ? h5.textContent.trim().toLowerCase() : "other"));
      });
      localiseRefs(r);
      sel.appendChild(new Option(r.dataset.label, r.id));
    });

    var label = document.createElement("label");
    label.className = "sel-label";
    label.htmlFor = sel.id;
    label.textContent = meta["position-label"] || "Our position";
    var control = document.createElement("div");
    control.className = "control";
    control.appendChild(label);
    control.appendChild(sel);
    c.insertBefore(control, responses[0] || null);

    function show(id) {
      responses.forEach(function (r) { r.classList.toggle("show", r.id === id); });
      sel.classList.toggle("chosen", !!id);
    }
    var saved = state.choices[c.id];
    if (saved && responses.some(function (r) { return r.id === saved; })) {
      sel.value = saved;
      show(saved);
    }
    sel.addEventListener("change", function () {
      if (sel.value) state.choices[c.id] = sel.value; else delete state.choices[c.id];
      save();
      show(sel.value);
      renderSummary();
    });
  });

  /* ---- full reference list, folded away at the foot of the page ---- */
  if (refsSection) {
    if (!refsDiv.children.length) {
      refsSection.remove();
    } else {
      refsSection.classList.add("all-refs");
      var h2 = child(refsSection, "h2");
      if (h2) h2.remove();
      var details = document.createElement("details");
      var summary = document.createElement("summary");
      summary.textContent = "All references (" + refsDiv.children.length + ")";
      details.appendChild(summary);
      details.appendChild(refsDiv);
      refsSection.appendChild(details);
    }
  }

  /* ---- summary of chosen positions ---- */
  function chosen() {
    return concerns.map(function (c) {
      var id = state.choices[c.id];
      var r = id && document.getElementById(id);
      if (!r || r.closest("section.level3") !== c) return null;
      var p = child(r, "p");
      return { concern: c.dataset.title, label: r.dataset.label, summary: p ? p.textContent.trim() : "" };
    }).filter(Boolean);
  }

  function renderSummary() {
    var items = chosen();
    var progress = document.getElementById("progress");
    progress.textContent = items.length + " / " + concerns.length + " positions chosen";
    progress.hidden = false;
    var body = document.getElementById("summary-body");
    body.textContent = "";
    if (!items.length) {
      var empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = "No positions chosen yet.";
      body.appendChild(empty);
      return;
    }
    items.forEach(function (it) {
      var h = document.createElement("h3");
      h.textContent = it.concern;
      var p = document.createElement("p");
      p.className = "stance";
      var strong = document.createElement("strong");
      strong.textContent = it.label + ". ";
      p.appendChild(strong);
      p.appendChild(document.createTextNode(it.summary));
      body.appendChild(h);
      body.appendChild(p);
    });
  }

  function asText() {
    var h1 = document.querySelector("h1");
    var lines = [(h1 ? h1.textContent.trim() : "Policy positions").toUpperCase()];
    if (meta.version) lines.push("Version " + meta.version);
    if (viewName) lines.push("View: " + viewName);
    if (workshop) lines.push("Workshop: " + workshop);
    lines.push("Date: " + new Date().toISOString().slice(0, 10), "");
    chosen().forEach(function (it) {
      lines.push(it.concern.toUpperCase(), "Position: " + it.label, it.summary, "");
    });
    return lines.join("\n");
  }

  document.getElementById("progress").addEventListener("click", function () {
    document.getElementById("summary").scrollIntoView({ behavior: "smooth" });
  });
  document.getElementById("print-btn").addEventListener("click", function () { window.print(); });
  document.getElementById("copy-btn").addEventListener("click", function () {
    var btn = this;
    navigator.clipboard.writeText(asText()).then(function () {
      btn.textContent = "Copied ✓";
      setTimeout(function () { btn.textContent = "Copy as text"; }, 1600);
    });
  });
  document.getElementById("reset-btn").addEventListener("click", function () {
    if (!confirm("Clear all selected positions?")) return;
    state = { choices: {} };
    save();
    concerns.forEach(function (c) {
      var sel = c.querySelector("select");
      sel.value = "";
      sel.dispatchEvent(new Event("change"));
    });
    renderSummary();
  });
  window.addEventListener("hashchange", function () { location.reload(); });

  renderSummary();
})();
