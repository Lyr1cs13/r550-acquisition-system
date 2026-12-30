"use strict";

const text = {
  label: ["EVENT REPLAY", "事件回放"],
  title: ["Follow a session, one event at a time.", "逐步查看一次采集会话"],
  intro: ["Python generated and verified these symbolic runs. Select an event to inspect its effect.",
    "本页只展示由 Python 生成并复核的合成示例。选择任意事件，查看状态和计数怎样变化。"],
  timeline: ["Event stream", "事件流"],
  transition: ["TRANSITION", "状态变化"],
  accepted: ["Accepted", "接收"],
  missing: ["Missing", "缺失"],
  rejected: ["Rejected", "拒绝"],
  previous: ["← Back", "← 上一步"],
  next: ["Next →", "下一步 →"],
  bytes: ["Inspect the complete synthetic JSON Lines trace", "展开完整的合成 JSON Lines 记录"],
  repeat: ["Reproduce in Python", "用 Python 复现"],
  complete: ["Complete", "正常结束"],
  pause: ["Pause & resume", "暂停与恢复"],
  fault: ["Receiver fault", "接收端异常"],
  cancel: ["Cancel", "主动取消"],
  cases: ["Examples", "示例"],
};

const meaning = {
  initial: ["The session has no lease and has read no items.", "尚未取得使用权，也没有读取输入。"],
  start: ["The lease is held and the gate reports ready.", "会话已取得独占使用权，就绪检查通过。"],
  accept: ["The receiver accepted an item. The trace keeps only the decision.", "接收端接受一项输入。事件流仅记录处理决定。"],
  uncertain: ["Readiness is unknown. The session releases the lease without reading the next item.",
    "就绪状态未知。会话暂停并释放使用权，下一项输入仍未读取。"],
  resume: ["The caller requested a resume. Both ownership and readiness were checked again.",
    "调用方请求恢复，系统重新核验独占使用权和就绪状态。"],
  gap: ["An explicit gap counts as missing. It leaves the session active.", "明确的缺失项单独计数，会话仍可继续。"],
  reject: ["The receiver declined this item. Earlier decisions remain intact.", "接收端拒绝当前输入，之前的决定保持不变。"],
  end: ["The source signalled a clean end. The lease is free.", "输入端正常结束，使用权已释放。"],
  fail: ["An adapter failed. The session released its lease and did not retry the item.",
    "适配器发生异常。会话释放使用权，不自动重试该项。"],
  cancel: ["The caller ended this session early. The lease is free.", "调用方提前结束会话，使用权已释放。"],
};

const byId = (id) => document.getElementById(id);
const runs = window.R550_EXAMPLES;
let language = 0;
let selected = "pause";
let position = 3;

function button(parent, label, click) {
  const element = document.createElement("button");
  element.type = "button";
  element.textContent = label;
  element.addEventListener("click", click);
  parent.append(element);
  return element;
}

function showStep(index) {
  const { steps, trace } = runs[selected];
  position = Math.max(0, Math.min(index, steps.length - 1));
  const current = steps[position];
  const previous = steps[Math.max(0, position - 1)];
  byId("transition").textContent = position ? previous.phase + " → " + current.phase : current.phase;
  byId("position").textContent = position + " / " + (steps.length - 1);
  byId("meaning").textContent = meaning[current.last || "initial"][language];
  for (const key of ["accepted", "missing", "rejected"]) {
    byId(key).textContent = current[key];
  }
  byId("event").textContent = trace.split("\n")[position];
  byId("previous").disabled = position === 0;
  byId("next").disabled = position === steps.length - 1;
  Array.from(byId("events").children).forEach((element, i) => {
    element.dataset.seen = String(i <= position);
    element.setAttribute("aria-current", i === position ? "step" : "false");
  });
}

function choose(name, index) {
  selected = name;
  const { steps, trace } = runs[selected];
  for (const control of byId("cases").children) {
    control.setAttribute("aria-pressed", String(control.dataset.case === name));
  }
  byId("events").replaceChildren();
  steps.forEach(({ last }, i) => {
    const node = button(byId("events"), last || "initial", () => showStep(i));
    const number = document.createElement("span");
    number.textContent = String(i).padStart(2, "0");
    node.prepend(number);
  });
  byId("trace").textContent = trace;
  byId("command").textContent = "python -m r550_acquisition demo --case " + selected;
  showStep(index);
}

function render() {
  document.documentElement.lang = language ? "zh-CN" : "en";
  document.title = "R550 · " + text.label[language];
  byId("language").textContent = language ? "English" : "中文";
  document.querySelectorAll("[data-text]").forEach((element) => {
    element.textContent = text[element.dataset.text][language];
  });
  const nav = byId("cases");
  nav.setAttribute("aria-label", text.cases[language]);
  nav.replaceChildren();
  for (const name of ["complete", "pause", "fault", "cancel"]) {
    const option = button(nav, text[name][language], () => choose(name, 0));
    option.dataset.case = name;
  }
  choose(selected, position);
}

byId("language").addEventListener("click", () => {
  language = 1 - language;
  render();
});
byId("next").addEventListener("click", () => showStep(position + 1));
byId("previous").addEventListener("click", () => showStep(position - 1));
render();
