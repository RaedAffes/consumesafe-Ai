/* ConsumeSafe browser behaviour: mobile menu, live search, and accessible results. */

(() => {
  "use strict";

  const header = document.querySelector("[data-site-header]");
  const menuToggle = document.querySelector("[data-menu-toggle]");
  const menuLabel = document.querySelector("[data-menu-label]");
  const navLinks = Array.from(document.querySelectorAll("[data-nav-link]"));
  const navAnchors = Array.from(document.querySelectorAll("#site-nav a"));
  const form = document.querySelector("[data-search-form]");
  const input = document.querySelector("[data-search-input]");
  const submit = document.querySelector("[data-search-submit]");
  const submitLabel = document.querySelector("[data-search-submit-label]");
  const results = document.querySelector("[data-results]");
  const recommendations = document.querySelector("[data-search-recommendations]");
  const recommendationList = document.querySelector("[data-recommendations-list]");
  const recommendationMessage = document.querySelector("[data-recommendations-message]");
  const examples = Array.from(document.querySelectorAll("[data-search-example]"));
  const focusSearchTriggers = Array.from(document.querySelectorAll("[data-focus-search]"));
  const desktopQuery = window.matchMedia("(min-width: 861px)");
  const reduceMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const MAX_QUERY_LENGTH = 80;

  let busy = false;
  let recommendationTimer = null;
  let recommendationController = null;
  let activeRecommendation = -1;

  /* ---------- Product recommendations ---------- */

  function closeRecommendations() {
    if (!recommendations || !recommendationList) return;
    recommendations.hidden = true;
    recommendationList.replaceChildren();
    recommendationMessage.textContent = "";
    input?.setAttribute("aria-expanded", "false");
    input?.removeAttribute("aria-activedescendant");
    activeRecommendation = -1;
  }

  function selectRecommendation(product) {
    if (!input) return;
    input.value = product.name;
    closeRecommendations();
    runSearch(product.name);
  }

  function renderRecommendations(items, message = "") {
    if (!recommendations || !recommendationList || !recommendationMessage) return;
    recommendationList.replaceChildren();
    recommendationMessage.textContent = message;

    items.forEach((product, index) => {
      const option = makeElement("button", "search-recommendation");
      option.type = "button";
      option.id = `product-recommendation-${index}`;
      option.setAttribute("role", "option");
      option.setAttribute("aria-selected", "false");
      option.append(makeElement("span", "search-recommendation__name", product.name));
      option.append(
        makeElement(
          "span",
          "search-recommendation__meta",
          `${product.brand} · ${product.category} · ${product.is_boycotted ? "Boycotted" : "Safe"}`
        )
      );
      option.addEventListener("click", () => selectRecommendation(product));
      recommendationList.append(option);
    });

    recommendations.hidden = false;
    input?.setAttribute("aria-expanded", "true");
    activeRecommendation = -1;
  }

  function setActiveRecommendation(index) {
    if (!recommendationList || !input) return;
    const options = Array.from(recommendationList.querySelectorAll('[role="option"]'));
    if (!options.length) return;
    activeRecommendation = (index + options.length) % options.length;
    options.forEach((option, optionIndex) => {
      const active = optionIndex === activeRecommendation;
      option.setAttribute("aria-selected", String(active));
    });
    input.setAttribute(
      "aria-activedescendant",
      options[activeRecommendation].id
    );
  }

  async function updateRecommendations(rawQuery) {
    if (!input || !recommendations || !recommendationList || !recommendationMessage) return;
    const query = String(rawQuery || "").trim().slice(0, MAX_QUERY_LENGTH);

    if (recommendationController) recommendationController.abort();
    if (!query) {
      closeRecommendations();
      return;
    }

    recommendationController = new AbortController();
    try {
      const response = await fetch(
        `/api/suggestions?q=${encodeURIComponent(query)}`,
        {
          headers: { Accept: "application/json" },
          credentials: "same-origin",
          signal: recommendationController.signal,
        }
      );
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.message || "Product recommendations are unavailable.");
      }
      const data = await response.json();
      renderRecommendations(
        data.recommendations || [],
        data.recommendations?.length ? "" : "No matching products found."
      );
    } catch (error) {
      if (!(error instanceof DOMException && error.name === "AbortError")) {
        renderRecommendations(
          [],
          error instanceof Error ? error.message : "Product recommendations are unavailable."
        );
      }
    }
  }

  input?.addEventListener("input", () => {
    if (recommendationTimer) window.clearTimeout(recommendationTimer);
    recommendationTimer = window.setTimeout(
      () => updateRecommendations(input.value),
      150
    );
  });

  input?.addEventListener("keydown", (event) => {
    if (recommendations?.hidden) return;
    const optionCount = recommendationList?.querySelectorAll('[role="option"]').length || 0;
    if (event.key === "ArrowDown" && optionCount) {
      event.preventDefault();
      setActiveRecommendation(activeRecommendation + 1);
    } else if (event.key === "ArrowUp" && optionCount) {
      event.preventDefault();
      setActiveRecommendation(
        activeRecommendation < 0 ? optionCount - 1 : activeRecommendation - 1
      );
    } else if (
      event.key === "Enter" &&
      activeRecommendation >= 0 &&
      recommendationList
    ) {
      event.preventDefault();
      recommendationList.querySelectorAll('[role="option"]')[activeRecommendation]?.click();
    } else if (event.key === "Escape") {
      closeRecommendations();
    }
  });

  /* ---------- Mobile menu ---------- */

  function menuIsOpen() {
    return header?.dataset.menuOpen === "true";
  }

  function setMenu(open) {
    if (!header || !menuToggle) return;
    header.dataset.menuOpen = open ? "true" : "false";
    menuToggle.setAttribute("aria-expanded", String(open));
    if (menuLabel) menuLabel.textContent = open ? "Close" : "Menu";
  }

  menuToggle?.addEventListener("click", () => {
    const open = !menuIsOpen();
    setMenu(open);
    if (open) navLinks[0]?.focus();
  });

  navAnchors.forEach((anchor) => {
    anchor.addEventListener("click", () => {
      if (menuIsOpen()) setMenu(false);
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menuIsOpen()) {
      setMenu(false);
      menuToggle?.focus();
    }
  });

  document.addEventListener("click", (event) => {
    if (!menuIsOpen() || !header) return;
    if (!header.contains(event.target)) setMenu(false);
  });

  if (typeof desktopQuery.addEventListener === "function") {
    desktopQuery.addEventListener("change", (event) => {
      if (event.matches) setMenu(false);
    });
  }

  /* ---------- Jump to search ---------- */

  focusSearchTriggers.forEach((trigger) => {
    trigger.addEventListener("click", (event) => {
      if (!input) return;
      event.preventDefault();
      input.focus({ preventScroll: true });
      input.scrollIntoView({
        behavior: reduceMotionQuery.matches ? "auto" : "smooth",
        block: "center",
      });
    });
  });

  /* ---------- Result rendering (DOM APIs only, no HTML injection) ---------- */

  function makeElement(tagName, className, text) {
    const node = document.createElement(tagName);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function buildAlternative(alternative) {
    const box = makeElement("div", "alternative");
    box.append(makeElement("p", "alternative__eyebrow", "Try a Tunisian alternative"));
    box.append(makeElement("h4", "alternative__name", alternative.name));
    box.append(makeElement("p", "alternative__brand", alternative.brand));
    box.append(makeElement("p", "alternative__description", alternative.description));
    return box;
  }

  function buildResultCard(item) {
    const boycotted = Boolean(item.is_boycotted);
    const card = makeElement(
      "article",
      `result-card ${boycotted ? "result-card--boycotted" : "result-card--safe"}`
    );

    const top = makeElement("div", "result-card__top");
    top.append(
      makeElement(
        "span",
        `badge ${boycotted ? "badge--boycott" : "badge--safe"}`,
        boycotted ? "Boycotted" : "Safe"
      )
    );
    top.append(makeElement("span", "result-card__category", item.category || "Other"));

    card.append(top);
    card.append(makeElement("h3", "result-card__name", item.name));
    card.append(makeElement("p", "result-card__brand", item.brand));

    if (boycotted) {
      if (item.reason) {
        const reason = makeElement("p", "result-card__reason");
        reason.append(makeElement("span", "result-card__label", "Why it is listed"));
        reason.append(document.createTextNode(item.reason));
        card.append(reason);
      }
      if (item.alternative) {
        card.append(buildAlternative(item.alternative));
      }
    } else {
      card.append(
        makeElement(
          "p",
          "result-card__reason",
          item.note || "Not on the boycott list in this catalog."
        )
      );
    }

    return card;
  }

  function buildSummary(data) {
    const summary = makeElement("p", "results-summary");
    summary.setAttribute("data-results-summary", "");

    if (!data.count) {
      summary.textContent = "No match in the local catalog.";
      return summary;
    }

    const noun = data.count === 1 ? "match" : "matches";
    summary.append(document.createTextNode(`${data.count} ${noun} · `));
    if (data.boycott_count) {
      summary.append(
        makeElement("strong", "", `${data.boycott_count} listed for boycott`)
      );
    } else {
      summary.append(document.createTextNode("none listed for boycott"));
    }
    return summary;
  }

  function renderResults(data) {
    if (!results) return;

    results.replaceChildren();

    const head = makeElement("div", "results-panel__head");
    const headingGroup = makeElement("div");
    headingGroup.append(makeElement("p", "eyebrow", "Check result"));

    const title = makeElement("h2", "results-title", `Results for “${data.query}”`);
    title.tabIndex = -1;
    title.setAttribute("data-results-title", "");
    headingGroup.append(title);
    head.append(headingGroup);
    head.append(buildSummary(data));
    results.append(head);

    if (Array.isArray(data.results) && data.results.length > 0) {
      const grid = makeElement("div", "results-grid");
      data.results.forEach((item) => grid.append(buildResultCard(item)));
      results.append(grid);
    } else {
      const empty = makeElement("div", "empty-state");
      empty.append(
        makeElement("h3", "empty-state__title", `We could not find “${data.query}”.`)
      );
      empty.append(
        makeElement(
          "p",
          "",
          "That does not mean the product is safe. It only means this local catalog has no match yet. Check the official BDS list before you buy, and ask the project team to add the product."
        )
      );
      results.append(empty);
    }

    if (data.disclaimer) {
      results.append(makeElement("p", "results-disclaimer", data.disclaimer));
    }

    results.hidden = false;
    title.focus({ preventScroll: true });
    results.scrollIntoView({
      behavior: reduceMotionQuery.matches ? "auto" : "smooth",
      block: "nearest",
    });
  }

  function renderError(message) {
    if (!results) return;

    results.replaceChildren();

    const head = makeElement("div", "results-panel__head");
    const title = makeElement("h2", "results-title", "Search is unavailable right now.");
    title.tabIndex = -1;
    head.append(title);
    results.append(head);

    const empty = makeElement("div", "empty-state");
    empty.setAttribute("role", "alert");
    empty.append(
      makeElement(
        "p",
        "",
        `${message} Please try again, or reload the page. No check was recorded.`
      )
    );
    results.append(empty);
    results.hidden = false;
    title.focus({ preventScroll: true });
  }

  function bumpChecksStat() {
    const stat = document.querySelector('[data-stat="checks"]');
    if (!stat) return;
    const current = Number.parseInt(stat.textContent || "0", 10);
    stat.textContent = String((Number.isFinite(current) ? current : 0) + 1);
  }

  function syncUrl(query) {
    if (!window.history || typeof window.history.replaceState !== "function") return;
    const url = new URL(window.location.href);
    if (query) {
      url.searchParams.set("q", query);
    } else {
      url.searchParams.delete("q");
    }
    window.history.replaceState({}, "", url);
  }

  function setBusy(isBusy) {
    busy = isBusy;
    if (submit) submit.disabled = isBusy;
    if (submitLabel) submitLabel.textContent = isBusy ? "Checking…" : "Check now";
    if (form) {
      if (isBusy) {
        form.setAttribute("aria-busy", "true");
      } else {
        form.removeAttribute("aria-busy");
      }
    }
  }

  async function runSearch(rawQuery, options = {}) {
    const { sync = true } = options;
    if (!form || !input || !results || busy) return;

    const query = String(rawQuery || "").trim().slice(0, MAX_QUERY_LENGTH);
    input.value = query;

    if (!query) {
      // An empty search is not useful. Return to the clean landing page.
      window.location.assign(form.getAttribute("action") || "/");
      return;
    }

    if (sync) syncUrl(query);
    setBusy(true);

    try {
      const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`, {
        method: "GET",
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });

      let data;
      try {
        data = await response.json();
      } catch (_error) {
        throw new Error("The server sent an invalid response.");
      }

      if (!response.ok) {
        throw new Error(
          data && data.message ? data.message : "The check could not be completed."
        );
      }

      renderResults(data);
      bumpChecksStat();
    } catch (error) {
      const message =
        error instanceof Error && error.message
          ? error.message
          : "The check could not be completed.";
      renderError(message);
    } finally {
      setBusy(false);
    }
  }

  form?.addEventListener("submit", (event) => {
    if (!input || !results) return;
    event.preventDefault();
    closeRecommendations();
    runSearch(input.value);
  });

  examples.forEach((button) => {
    button.addEventListener("click", () => {
      const query = button.getAttribute("data-search-example") || "";
      if (query) runSearch(query);
    });
  });
})();
