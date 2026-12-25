(() => {
  const SHOWN = { Playlists: 6, Scenarios: 8 };
  const GRID = "playlists-overview-grid", BOX = "playlists-overview-quick-filter";
  const meta = new Map();
  const words = (text) => text.toLowerCase().split(/\s+/).filter(Boolean);
  const plural = (n) => `${n} playlist${n === 1 ? "" : "s"}`;
  let typed = "";

  // Exact names first, then names that start with the text, then the rest;
  // among equals, a playlist the user shows, or the scenario in more playlists.
  const order = (item, text) => {
    const name = item.label.toLowerCase();
    return name === text ? 0 : name.startsWith(text) ? 1 : 2;
  };
  const fns = (window.dashMantineFunctions = window.dashMantineFunctions || {});
  fns.mockSearchFilter = ({ options, search }) => {
    const text = search.trim().toLowerCase(), parts = words(search);
    typed = search;
    if (!parts.length) return [];
    return options.map((group) => {
      const hits = [];
      for (const item of group.items) {
        meta.set(item.value, item);
        const name = item.label.toLowerCase();
        const code = item.value.startsWith("p:") ? item.value.slice(2).toLowerCase() : "";
        item.byCode = !!code && text.length > 3 && code.includes(text);
        if (item.byCode || parts.every((part) => name.includes(part))) hits.push(item);
      }
      hits.sort((a, b) => order(a, text) - order(b, text)
        || !!a.hidden - !!b.hidden || (b.codes?.length || 0) - (a.codes?.length || 0) || a.label.localeCompare(b.label));
      const some = hits.slice(0, SHOWN[group.group]);
      return { group: `${group.group} · ${some.length < hits.length ? `${some.length} of ${hits.length}` : hits.length}`, items: some };
    }).filter((group) => group.items.length);
  };

  const bold = (label) => {
    const h = window.React.createElement, parts = words(typed).sort((a, b) => b.length - a.length);
    if (!parts.length) return label;
    const pattern = new RegExp(`(${parts.map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "ig");
    return label.split(pattern).map((bit, i) => (i % 2 ? h("mark", { key: i }, bit) : bit));
  };
  fns.mockSearchOption = ({ option }) => {
    const h = window.React.createElement, item = meta.get(option.value) || option;
    const about = item.codes ? plural(item.codes.length)
      : [item.byCode ? item.value.slice(2) : null, item.kind, item.hidden ? "Hidden" : null].filter(Boolean).join(" · ");
    return h("div", { className: "mock-option" },
      h("span", { className: "mock-option-name" }, bold(item.label)),
      h("span", { className: "mock-option-meta" }, about));
  };

  // A scenario pick needs nothing here: it leaves the scenario's exact name in
  // the box, which the table answers. A playlist pick opens that playlist, and
  // the library reports only text, so the option is read as it is pressed.
  const choose = (value) => {
    if (!value?.startsWith("p:")) return;
    window.dash_clientside.set_props("playlists-location", { pathname: `/playlists/${value.slice(2)}` });
  };
  const optionValue = (el) => el?.getAttribute("value");
  document.addEventListener("click", (event) => {
    const option = event.target.closest?.("[data-combobox-option]");
    if (option) choose(optionValue(option));
    const sample = event.target.closest?.(".mock-try");
    if (!sample) return;
    const input = document.getElementById(BOX);
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, sample.dataset.try);
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.focus();
    input.click();
  }, true);
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.target.id !== BOX) return;
    choose(optionValue(document.querySelector("[data-combobox-option][data-combobox-selected]")));
  }, true);
  const width = () => { const el = document.getElementById("mock-width"); if (el) el.textContent = `${innerWidth}px wide`; };
  addEventListener("resize", width);

  // Every loaded playlist that holds a scenario named exactly this, or has
  // exactly this code. The same letters in another case count only when no
  // name matches as typed.
  const exactly = (text, data) => {
    const [playlists, scenarios] = data.map((group) => group.items);
    const same = scenarios.filter((item) => item.label === text);
    const loose = same.length ? same : scenarios.filter((item) => item.label.toLowerCase() === text.toLowerCase());
    const byCode = playlists.filter((item) => item.value.slice(2).toLowerCase() === text.toLowerCase());
    return { scenario: new Set(loose.flatMap((item) => item.codes)), code: new Set(byCode.map((item) => item.value.slice(2))) };
  };

  window.mockSearch = {
    async apply(value, showHidden, _rows, data) {
      width();
      const text = value.trim(), parts = words(text), exact = text ? exactly(text, data) : { scenario: new Set(), code: new Set() };
      const api = await window.dash_ag_grid.getApiAsync(GRID);
      api.setGridOption("isExternalFilterPresent", () => true);
      api.setGridOption("quickFilterText", "");
      api.setGridOption("doesExternalFilterPass", (node) => {
        const { code, hidden } = node.data;
        if (exact.scenario.has(code) || exact.code.has(code)) return true;
        return (showHidden || !hidden) && parts.every((part) => String(node.data.name).toLowerCase().includes(part));
      });
      const some = data[1].items.some((item) => parts.every((part) => item.label.toLowerCase().includes(part)));
      const message = some
        ? "No playlist names match. Pick a scenario from the list to see its playlists."
        : "No playlists or scenarios match.";
      api.setGridOption("overlayComponentParams", { noMatchingRows: { overlayText: message } });
      api.onFilterChanged();
      // The grid reads the message only as the overlay opens, so one already
      // open is reworded here.
      setTimeout(() => {
        const open = [...document.querySelectorAll(".playlist-overview-grid .ag-overlay *")]
          .find((el) => !el.children.length && el.textContent.trim());
        if (open && !api.getDisplayedRowCount()) open.textContent = message;
      }, 60);
      let hidden = 0;
      api.forEachNode((node) => { if (exact.scenario.has(node.data.code) && node.data.hidden) hidden += 1; });
      const line = document.getElementById("mock-readout"), all = exact.scenario.size;
      if (line) line.textContent = all
        ? `In ${plural(all)}${hidden ? ` · ${hidden === all ? "all" : hidden} hidden` : ""}` : "";
      return window.dash_clientside.no_update;
    },
  };
})();
