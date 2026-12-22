"use strict";

const { clips, framerate, primary } = JSON.parse(document.querySelector("#results").textContent);
const content = document.querySelector("#content");
const axis = document.querySelector("#axis select");
const tabs = document.querySelectorAll("nav button");
const colors = ["#2169ce", "#d35619", "#008671", "#8941ca", "#bc356d", "#52751a"];
// Limit the frame axis to whole numbers, even at maximum zoom.
const frameSteps = Array.from({ length: 10 }, (_, i) => [1, 2, 5].map((n) => n * 10 ** i)).flat();
const plots = [];
let view = "Overview";

function add(parent, tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  parent.append(node);
  return node;
}

function table(parent, headers) {
  const el = add(parent, "table");
  const head = el.createTHead().insertRow();
  for (const header of headers) add(head, "th", header);
  return el.createTBody();
}

function clipLabel(parent, clip) {
  add(parent, "span", "", "dot").style.setProperty("--color", clip.color);
  parent.append(clip.label);
}

function format(value) {
  return Number.isFinite(value) ? value.toFixed(3) : "—";
}

const scores = [];
for (const [metric, keys] of Object.entries(primary)) {
  for (const key of keys) {
    if (!clips.some((c) => c.metrics[metric]?.[key])) continue;
    const label =
      metric === "vif" ? "VIF " + key.slice(-1) : metric === "psnr" ? "PSNR (dB)" : metric.toUpperCase();
    scores.push({ metric, key, label });
  }
}

function summary() {
  const body = table(document.querySelector("#summary"), [
    "Clip",
    "Frames",
    ...scores.map((s) => s.label),
  ]);
  const names = new Map();
  clips.forEach((clip, index) => {
    const count = (names.get(clip.name) || 0) + 1;
    names.set(clip.name, count);
    clip.label = clip.name + (count > 1 ? " (" + count + ")" : "");
    clip.color = colors[index % colors.length];
    clip.visible = true;
    const row = body.insertRow();
    const cell = row.insertCell();
    if (clips.length > 1) {
      const label = add(cell, "label");
      const check = add(label, "input");
      check.type = "checkbox";
      check.checked = true;
      check.style.setProperty("--color", clip.color);
      check.onchange = () => {
        clip.visible = check.checked;
        render();
      };
      label.append(clip.label);
    } else {
      clipLabel(cell, clip);
    }
    row.insertCell().textContent = Math.max(
      ...Object.values(clip.metrics).map((m) => m.n.length),
    ).toLocaleString();
    for (const { metric, key } of scores) {
      const avg = clip.stats[metric]?.[key]?.average;
      row.insertCell().textContent = format(avg);
    }
  });
}

function chart(title, lines, ssim = false) {
  const panel = add(content, "section", "", "panel chart");
  const heading = add(panel, "div", "", "row");
  add(heading, "h2", title + (ssim ? " × 100" : ""));
  const host = add(panel, "div");
  const time = axis.selectedIndex === 1;
  const data = lines.map(({ frames, values }) => [
    time ? frames.map((n) => (n - 1) / framerate) : frames,
    values.map((v) => (Number.isFinite(v) ? v * (ssim ? 100 : 1) : null)),
  ]);
  if (!data.some(([, values]) => values.some(Number.isFinite))) {
    add(host, "p", "No finite values to plot. See the data table for individual frames.");
    return;
  }
  const grid = { stroke: "#e5edf4", width: 1 };
  const axes = { stroke: "#52677b", grid, ticks: { show: false } };
  const plot = new uPlot(
    {
      width: host.clientWidth,
      height: 245,
      scales: { x: { time: false } },
      axes: [
        { ...axes, incrs: time ? undefined : frameSteps },
        { ...axes, size: 64 },
      ],
      series: [
        { label: time ? "Time (s)" : "Frame" },
        ...lines.map((line) => ({
          label: line.label,
          stroke: line.color,
          width: 1.8,
          value: (_, v) => format(v),
        })),
      ],
    },
    uPlot.join(data),
    host,
  );
  plots.push(plot);
  const x = plot.data[0];
  if (x.length < 3) return;

  function zoom(factor) {
    const { min, max } = plot.scales.x;
    const center = (min + max) / 2;
    const span = Math.max((max - min) * factor, time ? 2 / framerate : 2);
    plot.setScale("x", {
      min: Math.max(x[0], center - span / 2),
      max: Math.min(x[x.length - 1], center + span / 2),
    });
  }
  const controls = add(heading, "div", "", "row push");
  for (const [label, symbol, factor] of [
    ["Zoom in", "+", 0.5],
    ["Zoom out", "−", 2],
  ]) {
    const button = add(controls, "button", symbol);
    button.setAttribute("aria-label", label);
    button.onclick = () => zoom(factor);
  }
  add(controls, "button", "Reset").onclick = () =>
    plot.setScale("x", { min: x[0], max: x[x.length - 1] });
}

function overview(selected) {
  for (const { metric, key, label } of scores) {
    const lines = selected
      .filter((c) => c.metrics[metric]?.[key])
      .map((c) => ({
        frames: c.metrics[metric].n,
        values: c.metrics[metric][key],
        label: c.label,
        color: c.color,
      }));
    if (lines.length) chart(label, lines, metric === "ssim");
  }
}

function components(selected) {
  for (const clip of selected) {
    for (const metric of ["psnr", "ssim", "msad", "vif"]) {
      const series = clip.metrics[metric];
      if (!series) continue;
      const keys = metric === "vif" ? primary.vif : ["y", "u", "v"].map((k) => metric + "_" + k);
      const lines = keys
        .filter((k) => series[k])
        .map((key, i) => ({
          frames: series.n,
          values: series[key],
          color: colors[i],
          label: metric === "vif" ? "Scale " + key.slice(-1) : key.slice(-1).toUpperCase(),
        }));
      if (lines.length) {
        const label = metric === "psnr" ? "PSNR (dB)" : metric.toUpperCase();
        chart(clip.label + " · " + label, lines, metric === "ssim");
      }
    }
  }
}

function statistics(selected) {
  for (const metric of Object.keys(primary)) {
    const group = selected.filter((c) => c.metrics[metric]);
    if (!group.length) continue;
    add(content, "h2", metric.toUpperCase());
    const body = table(add(content, "section", "", "panel scroll"), [
      "Clip",
      "Metric",
      "Average",
      "Median",
      "Std. dev.",
      "Min",
      "Max",
    ]);
    const keys = new Set(group.flatMap((c) => Object.keys(c.metrics[metric])));
    keys.delete("n");
    for (const key of keys) {
      for (const clip of group) {
        if (!clip.metrics[metric][key]) continue;
        const row = body.insertRow();
        clipLabel(row.insertCell(), clip);
        row.insertCell().textContent = key;
        for (const stat of ["average", "median", "stdev", "min", "max"]) {
          row.insertCell().textContent = format(clip.stats[metric][key]?.[stat]);
        }
      }
    }
  }
}

function distributions(selected) {
  for (const { metric, key, label } of scores) {
    const boxes = [];
    for (const clip of selected) {
      const values = clip.metrics[metric]?.[key]?.filter(Number.isFinite);
      if (!values?.length) continue;
      values.sort((a, b) => a - b);
      const points = [0, 0.25, 0.5, 0.75, 1].map((q) => {
        const index = (values.length - 1) * q;
        const i = Math.floor(index);
        return values[i] + (values[Math.ceil(index)] - values[i]) * (index - i);
      });
      boxes.push({ clip, points });
    }
    if (!boxes.length) continue;
    add(content, "h2", label);
    const body = table(add(content, "section", "", "panel scroll"), [
      "Clip",
      "Min to max",
      "Min",
      "Q1",
      "Median",
      "Q3",
      "Max",
    ]);
    const min = Math.min(...boxes.map((b) => b.points[0]));
    const max = Math.max(...boxes.map((b) => b.points[4]));
    for (const { clip, points } of boxes) {
      const row = body.insertRow();
      clipLabel(row.insertCell(), clip);
      const box = add(row.insertCell(), "div", "", "box");
      box.style.setProperty("--color", clip.color);
      const position = points.map((v) => (max === min ? 50 : (100 * (v - min)) / (max - min)));
      for (const [name, i, j] of [
        ["range", 0, 4],
        ["quartiles", 1, 3],
        ["median", 2, 2],
      ]) {
        const part = add(box, "span", "", name);
        part.style.left = position[i] + "%";
        part.style.width = position[j] - position[i] + "%";
      }
      for (const value of points) row.insertCell().textContent = format(value);
    }
  }
}

function columnName(metric, key) {
  return key === metric || key.startsWith(metric + "_") ? key : metric + "." + key;
}

// Merge by actual frame number, including missing and subsampled measurements.
function frameRows(clip) {
  const frames = new Map();
  for (const [metric, series] of Object.entries(clip.metrics)) {
    const keys = Object.keys(series).filter((key) => key !== "n");
    series.n.forEach((n, i) => {
      if (!frames.has(n)) frames.set(n, { Clip: clip.label, Frame: n });
      const row = frames.get(n);
      for (const key of keys) row[columnName(metric, key)] = series[key][i];
    });
  }
  return Array.from(frames.values()).sort((a, b) => a.Frame - b.Frame);
}

function matches(value, input) {
  if (!input) return true;
  if (value == null) return false;
  const comparison = input.match(/^(>=|<=|>|<|=)\s*(.+)$/);
  if (!comparison) return String(value).toLowerCase().includes(input.toLowerCase());
  const n = Number(comparison[2]);
  switch (comparison[1]) {
    case ">":
      return value > n;
    case "<":
      return value < n;
    case ">=":
      return value >= n;
    case "<=":
      return value <= n;
    case "=":
      return value === n;
  }
}

function downloadCsv(headers, rows) {
  function quote(value) {
    const text = String(value ?? "");
    const prefix = typeof value === "string" && /^[=+\-@\t\r]/.test(text) ? "'" : "";
    return '"' + prefix + text.replaceAll('"', '""') + '"';
  }
  const lines = [headers.map(quote).join(",")];
  for (const row of rows) lines.push(headers.map((key) => quote(row[key])).join(","));
  const link = document.createElement("a");
  link.download = "metrics.csv";
  link.href = URL.createObjectURL(new Blob([lines.join("\r\n")], { type: "text/csv" }));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function dataTable(selected) {
  const tools = add(content, "div", "", "row tools");
  const groups = new Map();
  for (const metric of Object.keys(primary)) {
    const keys = new Set(selected.flatMap((c) => Object.keys(c.metrics[metric] || {})));
    keys.delete("n");
    if (!keys.size) continue;
    const label = add(tools, "label");
    const check = add(label, "input");
    check.type = "checkbox";
    check.checked = true;
    check.onchange = build;
    label.append(metric.toUpperCase());
    groups.set(
      check,
      [...keys].map((key) => columnName(metric, key)),
    );
  }
  const download = add(tools, "button", "Export CSV", "push");
  add(
    content,
    "p",
    "Click headers to sort. Shift-click to sort by another column. Filter by text or a comparison such as <90.",
  );
  const pager = add(content, "div", "", "row tools");
  const status = add(pager, "span");
  const prev = add(pager, "button", "Previous", "push");
  const next = add(pager, "button", "Next");
  const panel = add(content, "section", "", "panel scroll");
  const rows = selected.flatMap(frameRows);
  const pageSize = 50;

  function build() {
    const headers = ["Clip", "Frame"];
    for (const [check, keys] of groups) if (check.checked) headers.push(...keys);
    panel.replaceChildren();
    const body = table(panel, []);
    const head = body.parentNode.tHead;
    const filters = head.insertRow();
    const inputs = new Map();
    const buttons = new Map();
    let sorts = [];
    let filtered = rows;
    let start = 0;

    function display() {
      body.replaceChildren();
      for (const row of filtered.slice(start, start + pageSize)) {
        const tr = body.insertRow();
        for (const key of headers) tr.insertCell().textContent = row[key] ?? "—";
      }
      prev.disabled = start === 0;
      next.disabled = start + pageSize >= filtered.length;
      status.textContent = filtered.length
        ? start + 1 + "–" + Math.min(filtered.length, start + pageSize) + " of " + filtered.length
        : "No matching frames";
    }

    function update() {
      const active = [...inputs].filter(([, input]) => input.value);
      filtered = rows.filter((row) => active.every(([key, input]) => matches(row[key], input.value)));
      if (sorts.length)
        filtered.sort((a, b) => {
          for (const { key, direction } of sorts) {
            if (a[key] == null && b[key] == null) continue;
            if (a[key] == null) return 1;
            if (b[key] == null) return -1;
            if (a[key] < b[key]) return -direction;
            if (a[key] > b[key]) return direction;
          }
          return 0;
        });
      start = 0;
      display();
    }

    for (const key of headers) {
      const button = add(add(head.rows[0], "th"), "button", key);
      buttons.set(key, button);
      button.onclick = (event) => {
        const current = sorts.find((s) => s.key === key);
        sorts = event.shiftKey ? sorts.filter((s) => s !== current) : [];
        sorts.push({ key, direction: current ? -current.direction : 1 });
        for (const [name, el] of buttons) el.textContent = name;
        for (const s of sorts) buttons.get(s.key).append(s.direction === 1 ? " ↑" : " ↓");
        update();
      };
      const input = add(add(filters, "th"), "input");
      input.type = "search";
      input.placeholder = "Filter";
      input.setAttribute("aria-label", "Filter " + key);
      input.oninput = update;
      inputs.set(key, input);
    }
    prev.onclick = () => {
      start -= pageSize;
      display();
    };
    next.onclick = () => {
      start += pageSize;
      display();
    };
    download.onclick = () => downloadCsv(headers, filtered);
    display();
  }
  build();
}

function render() {
  for (const plot of plots) plot.destroy();
  plots.length = 0;
  content.replaceChildren();
  const selected = clips.filter((c) => c.visible);
  document.querySelector("#controls").hidden =
    !selected.length || (view !== "Overview" && view !== "Components");
  if (!selected.length) {
    add(content, "p", "Select a clip above to see its results.");
    return;
  }
  switch (view) {
    case "Overview":
      overview(selected);
      break;
    case "Components":
      components(selected);
      break;
    case "Distributions":
      distributions(selected);
      break;
    case "Statistics":
      statistics(selected);
      break;
    case "Data table":
      dataTable(selected);
      break;
  }
  if (!content.childElementCount) add(content, "p", "No data available for this view.");
}

for (const tab of tabs) {
  tab.onclick = () => {
    for (const item of tabs) item.setAttribute("aria-pressed", String(item === tab));
    view = tab.textContent;
    render();
  };
}
window.addEventListener("resize", () => {
  for (const plot of plots)
    plot.setSize({ width: plot.root.parentElement.clientWidth, height: plot.height });
});
axis.parentElement.hidden = !framerate;
axis.onchange = render;
summary();
render();
