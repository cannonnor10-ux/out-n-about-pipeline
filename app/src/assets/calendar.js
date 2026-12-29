(() => {
  "use strict";
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  // The catalog is built weekly. Resolve the local day each time a visitor opens it.
  const utah = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Denver", year: "numeric", month: "2-digit", day: "2-digit"
  });
  function today(now = new Date()) {
    const p = Object.fromEntries(utah.formatToParts(now).map(x => [x.type, x.value]));
    return [p.year, p.month, p.day].join("-");
  }
  // Calendar arithmetic uses civil dates, independent of browser time zone and DST.
  const date = key => new Date(key + "T12:00Z");
  const iso = d => d.toISOString().slice(0, 10);
  const label = (key, options) => date(key).toLocaleDateString("en-US", {timeZone:"UTC", ...options});
  const shortDate = key => label(key, {month:"short", day:"numeric"});
  const amount = n => n + (n === 1 ? " event" : " events");
  function move(key, n, byMonth = false) {
    const d = date(key);
    if (byMonth) {
      const day = d.getUTCDate();
      d.setUTCMonth(d.getUTCMonth() + n + 1, 0);
      d.setUTCDate(Math.min(day, d.getUTCDate()));
    } else d.setUTCDate(d.getUTCDate() + n);
    return iso(d);
  }

  function mount(data, open) {
    const rows = $$("#list .ev"), groups = $$("#list [data-group]");
    const grid = $("#calgrid"), head = $("#calhead"), summary = $("#cal-summary");
    const town = $("#town"), type = $("#type"), free = $("#free"), q = $("#q");
    const weekend = $('[data-when="weekend"]'), family = $('[data-flag="family"]');
    const hash = new URLSearchParams(location.hash.slice(1));
    const event = data.events[hash.get("e")];
    let current = today(), selected = event?.date || current;
    let mode = "day", searching = hash.has("search") || hash.get("when") === "weekend" || hash.has("cat");
    let weekendsOnly = hash.get("when") === "weekend", familiesOnly = false;
    if (hash.has("cat")) type.value = hash.get("cat");

    function monthGrid(counts) {
      const first = selected.slice(0,8) + "01";
      const offset = (date(first).getUTCDay() + 6) % 7;
      const days = date(move(move(first, 1, true), -1)).getUTCDate();
      const fragment = document.createDocumentFragment();
      for (const day of "MTWTFSS") {
        const b = document.createElement("b");
        b.textContent = day;
        fragment.append(b);
      }
      for (let i = -offset; i < days || (i + offset) % 7; i++) {
        const key = move(first, i), n = counts.get(key) || 0;
        const cell = document.createElement("button");
        cell.className = "cell" + (i < 0 || i >= days ? " ghost" : "");
        cell.dataset.date = key;
        cell.setAttribute("aria-pressed", key === selected);
        if (key === current) cell.setAttribute("aria-current", "date");
        cell.setAttribute("aria-label", label(key, {dateStyle:"full"}) + ", " + amount(n));
        cell.textContent = date(key).getUTCDate();
        const dots = document.createElement("span");
        dots.className = "spots";
        for (let j = 0; j < Math.min(3, n); j++) dots.append(document.createElement("i"));
        cell.append(dots);
        fragment.append(cell);
      }
      const focused = grid.contains(document.activeElement);
      grid.replaceChildren(fragment);
      if (focused) grid.querySelector('[aria-pressed=true]').focus({preventScroll:true});
    }

    function render() {
      const month = mode === "month";
      document.body.dataset.view = searching ? "search" : mode;
      head.hidden = searching;
      $("#plan").hidden = false;
      $("#findevents").hidden = !searching;
      $("#daylinks").hidden = month || searching;
      grid.hidden = summary.hidden = !month || searching;
      $("#period-name").textContent = label(selected, month ? {month:"long"} : {weekday:"long"});
      $("#period-sub").textContent = month ? selected.slice(0,4) : shortDate(selected) + ", " + selected.slice(0,4);
      $(".period h1").classList.toggle("long", $("#period-name").textContent.length > 8);
      $$(".modes button").forEach(b => b.setAttribute("aria-pressed", b.dataset.view === mode));
      $$(".period button").forEach(b => b.setAttribute("aria-label", (+b.dataset.step < 0 ? "Previous " : "Next ") + mode));
      $$("#daylinks button").forEach(b => {
        const day = move(selected, +b.dataset.step);
        b.querySelector("span").textContent = day === current ? "Today" : shortDate(day);
      });
      weekend.setAttribute("aria-pressed", weekendsOnly);
      family.setAttribute("aria-pressed", familiesOnly);
      const query = q.value.toLowerCase().trim();
      const friday = move(current, 5 - (date(current).getUTCDay() || 7)), sunday = move(friday, 2);
      const counts = new Map();
      let shown = 0, next;
      for (const row of rows) {
        const d = row.dataset, key = d.date;
        const match = (!town.value || town.value === d.etown) && (!type.value || type.value === d.cat)
          && (!free.checked || d.free === "1") && (!familiesOnly || d.family === "1")
          && (!weekendsOnly || (key >= friday && key <= sunday))
          && (!query || (d.q + " " + d.etown.toLowerCase()).includes(query));
        if (match) {
          counts.set(key, (counts.get(key) || 0) + 1);
          if (!next && key > selected) next = key;
        }
        const visible = match && (searching || key === selected);
        row.hidden = !visible;
        row.classList.toggle("lead", visible && !shown && !month && !searching);
        if (visible) shown++;
      }
      groups.forEach(g => g.hidden = !searching || !counts.has(g.dataset.group));
      if (!grid.hidden) monthGrid(counts);
      $("#cal-summary strong").textContent = label(selected, {weekday:"short", month:"short", day:"numeric"});
      $("#count").textContent = amount(shown);
      const stamp = $("#daily .stamp");
      stamp.hidden = searching || month || !shown;
      stamp.dataset.date = selected;
      stamp.innerHTML = "<span>" + label(selected,{weekday:"short"}) + "</span><b>" +
        date(selected).getUTCDate() + "</b><span>" + label(selected,{month:"short"}) + "</span>";
      const filtered = town.value || type.value || free.checked || weekendsOnly || familiesOnly || query;
      $("#nomatch").hidden = !!shown || !rows.length;
      $("#nomatch p").textContent = searching ? "No events match your search." :
        (filtered ? "No matching events on " : "No events listed for ") + shortDate(selected) + ".";
      $("#clear-cal").hidden = !filtered;
      $("#next-date").hidden = !next || searching;
      if (next) {
        $("#next-date").textContent = "Next events · " + shortDate(next);
        $("#next-date").onclick = () => navigate(next, "day");
      }
    }

    function navigate(key, view) {
      if (searching) {
        weekendsOnly = familiesOnly = searching = false;
        q.value = "";
        history.replaceState(null, "", location.pathname + location.search);
      }
      selected = key;
      mode = view;
      render();
      if (head.getBoundingClientRect().top <= 0 || scrollY > $("#hero").offsetHeight - head.offsetHeight)
        scrollTo(0, $("#hero").offsetHeight - head.offsetHeight);
      if (!matchMedia("(prefers-reduced-motion:reduce)").matches) {
        (mode === "day" ? $("#daily") : grid).animate(
          [{opacity:.25, transform:"translateY(5px)"}, {opacity:1, transform:"none"}], {duration:240, easing:"ease-out"});
      }
    }
    const step = n => navigate(move(selected, n, mode === "month"), mode);
    $$("[data-step]").forEach(b => b.onclick = () => step(+b.dataset.step));
    $$(".modes button").forEach(b => b.onclick = () => navigate(selected, b.dataset.view));
    summary.onclick = () => navigate(selected, "day");
    grid.onclick = e => {
      const key = e.target.closest("button")?.dataset.date;
      if (key) navigate(key, key === selected ? "day" : "month");
    };
    for (const area of [head, grid, $("#daily")]) {
      let start;
      area.addEventListener("touchstart", e => { start = e.touches.length === 1 ? e.touches[0] : null; }, {passive:true});
      area.addEventListener("touchend", e => {
        if (!start || searching || e.touches.length) return;
        const dx = e.changedTouches[0].clientX - start.clientX;
        if (Math.abs(dx) > Math.max(55, 2 * Math.abs(e.changedTouches[0].clientY - start.clientY))) step(dx < 0 ? 1 : -1);
        start = null;
      }, {passive:true});
    }
    for (const control of [town, type, free]) control.onchange = render;
    q.oninput = render;
    weekend.onclick = () => { weekendsOnly = !weekendsOnly; render(); };
    family.onclick = () => { familiesOnly = !familiesOnly; render(); };
    $("#clear-cal").onclick = () => {
      weekendsOnly = familiesOnly = free.checked = false;
      q.value = type.value = town.value = "";
      render();
    };
    $("#endsearch").onclick = () => navigate(selected, mode);
    $('#hero a[href="/events.html#search"]').onclick = e => {
      if (e.metaKey || e.ctrlKey) return;
      e.preventDefault();
      searching = true;
      render();
      q.focus();
    };
    const pin = () => head.classList.toggle("pinned", scrollY >= $("#hero").offsetHeight - head.offsetHeight);
    window.addEventListener("scroll", pin, {passive:true});
    window.addEventListener("resize", pin);
    function refreshToday() {
      const now = today();
      if (now === current) return;
      if (selected === current) selected = now;
      current = now;
      render();
    }
    window.addEventListener("pageshow", refreshToday);
    document.addEventListener("visibilitychange", refreshToday);
    setInterval(refreshToday, 60000);
    render();
    if (event?.date) open(event.id);
    else if (hash.has("search")) q.focus();
  }
  window.onaCalendar = {mount, today, move};
})();
