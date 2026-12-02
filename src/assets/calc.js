/* Prediction-market tax estimator. Runs only in your browser: no network requests, no storage, no cookies.
   A CSV you choose is read with FileReader in this tab and is never uploaded. Mirrors src/calc.py (figures in window.PT_TAX). */
(function () {
  "use strict";
  var D = window.PT_TAX; if (!D) return;
  var S = D.statuses;
  var TREAT = {ordinary: "Treated as ordinary income (net gain)", gambling: "Treated as gambling winnings and losses", s1256: "Treated as Section 1256 contracts (60/40)"};
  var RE = /^[+-]?(\d+\.?\d*|\.\d+)$/;
  function num(x) {
    var t = String(x == null ? "" : x).replace(/,/g, "").replace(/\$/g, "").trim();
    if (!RE.test(t)) return null;
    var v = parseFloat(t); return v >= 0 ? v : null;
  }
  function or0(v) { return v === null || v === 0 ? 0 : v; }
  function r2(x) { return Math.floor(x * 100 + 1e-9 + 0.5) / 100; }
  function money(v) {
    if (v === null || v === undefined) return "-";
    var neg = v < 0, a = Math.abs(v), whole = Math.floor(a + 1e-9), cents = Math.floor((a - whole) * 100 + 0.5);
    if (cents === 100) { whole += 1; cents = 0; }
    return (neg ? "-$" : "$") + String(whole).replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (cents ? "." + (cents < 10 ? "0" : "") + cents : "");
  }
  function bracket(st, ti) {
    var b = st.brackets, tax = 0;
    for (var i = 0; i < b.length; i++) {
      var lo = b[i][0], rate = b[i][1], hi = i + 1 < b.length ? b[i + 1][0] : null;
      if (ti > lo) tax += ((hi === null ? ti : Math.min(ti, hi)) - lo) * rate;
    }
    return tax;
  }
  function cgtax(st, ti, lt) {
    var z = st.cg[0], f = st.cg[1], o = ti - lt;
    var a0 = Math.min(lt, Math.max(0, Math.min(ti, z) - o));
    var a15 = Math.min(lt - a0, Math.max(0, Math.min(ti, f) - Math.max(o, z)));
    var a20 = lt - a0 - a15;
    return Math.min(bracket(st, o) + 0.15 * a15 + 0.2 * a20, bracket(st, ti));
  }
  function compute(s) {
    var notes = [];
    var sk = S.hasOwnProperty(s.status) ? s.status : "single", st = S[sk];
    var tk = TREAT.hasOwnProperty(s.treatment) ? s.treatment : "ordinary";
    var other = num(s.other);
    if (other === null) { notes.push("Enter your other income to make the estimate meaningful; we use $0."); other = 0; }
    var g = or0(num(s.gains)), l = or0(num(s.losses)), fee = or0(num(s.fees));
    var item = or0(num(s.itemized)), rate = or0(num(s.stateRate));
    if (rate > 20) { rate = 20; notes.push("State rate capped at 20% for this estimate."); }
    var paid = or0(num(s.paid));
    var std = st.std, ded0 = Math.max(std, item);
    var ti0 = Math.max(0, other - ded0), tax0 = bracket(st, ti0);
    var net = g - l - fee, ded1 = ded0, allowed = 0, income = 0, ti1, tax1;
    if (tk === "ordinary") {
      income = Math.max(0, net);
      if (net < 0) notes.push("Your entries show a net loss of " + money(r2(-net)) + ". The sources we cite don't settle whether or how that loss offsets other income under this assumption, so the estimate counts it as $0.");
      ti1 = Math.max(0, other + income - ded1); tax1 = bracket(st, ti1);
    } else if (tk === "gambling") {
      income = g;
      allowed = Math.min(D.wagerLossPct * (l + fee), g);
      ded1 = Math.max(std, item + allowed);
      if (item + allowed > std) {
        notes.push("Itemizing: " + money(r2(allowed)) + " of losses allowed (90% of " + money(r2(l + fee)) + " in losses and fees, capped at winnings), plus " + money(r2(item)) + " of other itemized deductions.");
      } else if (l + fee > 0) {
        notes.push("Your standard deduction (" + money(std) + ") is larger than itemizing (" + money(r2(item + allowed)) + "), so gambling losses don't reduce this estimate. The IRS says gambling losses are deductible only if you itemize.");
      }
      ti1 = Math.max(0, other + income - ded1); tax1 = bracket(st, ti1);
    } else {
      if (net >= 0) {
        income = net;
        ti1 = Math.max(0, other + income - ded1);
        var lt = Math.min(D.s1256.long * net, ti1);
        tax1 = cgtax(st, ti1, lt);
      } else {
        var used = Math.min(-net, st.capLoss);
        notes.push("Net loss of " + money(r2(-net)) + ": the estimate deducts " + money(used) + " against other income (the capital loss limit in IRS Topic 409). Carryovers and the Section 1256 loss carryback aren't modeled.");
        income = -used;
        ti1 = Math.max(0, other - used - ded1); tax1 = bracket(st, ti1);
      }
    }
    var fed = tax1 - tax0, state = Math.max(0, net) * rate / 100, total = fed + state;
    return {status: st.label, treatment: TREAT[tk], ti0: r2(ti0), ti1: r2(ti1), tax0: r2(tax0), tax1: r2(tax1), fed: r2(fed),
            state: r2(state), total: r2(total), paid: r2(paid), remaining: r2(Math.max(0, total - paid)), net: r2(net), gains: r2(g), losses: r2(l), fees: r2(fee),
            ded0: r2(ded0), ded1: r2(ded1), allowed: r2(allowed), rate: r2(rate), notes: notes};
  }
  function summary(r, checked) {
    var lines = ["ROUGH ESTIMATE FOR DISCUSSION WITH A TAX PROFESSIONAL (not tax advice)", "Tax year 2026, federal (IRS Rev. Proc. 2025-32). Figures checked " + checked + ".", "",
      "Filing status: " + r.status, "Treatment assumption chosen by the user: " + r.treatment, "",
      "Prediction-market totals entered:", "  Gains (winning positions): " + money(r.gains), "  Losses (losing positions): " + money(r.losses),
      "  Fees not already included: " + money(r.fees), "  Net result: " + money(r.net), "",
      "Deduction used without prediction markets: " + money(r.ded0), "Deduction used with prediction markets: " + money(r.ded1),
      "Taxable income without / with: " + money(r.ti0) + " / " + money(r.ti1), "Federal income tax without / with: " + money(r.tax0) + " / " + money(r.tax1),
      "Estimated extra federal tax: " + money(r.fed), "Estimated state tax at " + String(r.rate) + "% of net gain: " + money(r.state),
      "Estimated total: " + money(r.total), "Already paid or withheld (user-entered): " + money(r.paid), "Estimated remaining: " + money(r.remaining)];
    if (r.notes.length) { lines.push("", "Notes:"); r.notes.forEach(function (n) { lines.push("  - " + n); }); }
    lines.push("", "Not included: credits, AMT, net investment income tax, self-employment tax, phase-outs, other deductions,",
      "carryovers, and state-specific rules. We found no IRS guidance written specifically for prediction-market",
      "event contracts, so the treatment above is an assumption. Confirm it and every figure with a CPA or enrolled agent.");
    return lines.join("\n");
  }
  function csvNum(x) {
    var t = String(x).trim().replace(/,/g, "").replace(/\$/g, "").replace(/ /g, ""), neg = false;
    if (t.length > 2 && t.charAt(0) === "(" && t.charAt(t.length - 1) === ")") { neg = true; t = t.slice(1, -1); }
    if (!RE.test(t)) return null;
    var v = parseFloat(t); return neg ? -v : v;
  }
  function anyText(row) { for (var k = 0; k < row.length; k++) if (row[k].trim()) return true; return false; }
  function parseCSV(text) {
    if (text.charAt(0) === "\ufeff") text = text.slice(1);
    var rows = [], row = [], field = "", q = false, i = 0, c;
    while (i < text.length) {
      c = text.charAt(i);
      if (q) {
        if (c === '"') { if (i + 1 < text.length && text.charAt(i + 1) === '"') { field += '"'; i++; } else q = false; }
        else field += c;
      } else if (c === '"') q = true;
      else if (c === ",") { row.push(field); field = ""; }
      else if (c === "\n" || c === "\r") {
        if (c === "\r" && i + 1 < text.length && text.charAt(i + 1) === "\n") i++;
        row.push(field); field = "";
        if (anyText(row)) rows.push(row);
        row = [];
      } else field += c;
      i++;
    }
    row.push(field);
    if (anyText(row)) rows.push(row);
    return rows;
  }
  var GUESS = ["realized pnl", "realized_pnl", "pnl", "profit", "realized", "gain", "net"];
  function guess(headers) {
    var h = headers.map(function (x) { return x.trim().toLowerCase(); }), pnl = -1, fee = -1, k, i;
    for (k = 0; k < GUESS.length && pnl < 0; k++) for (i = 0; i < h.length; i++) if (h[i].indexOf(GUESS[k]) >= 0) { pnl = i; break; }
    for (i = 0; i < h.length; i++) if (h[i].indexOf("fee") >= 0) { fee = i; break; }
    return [pnl, fee];
  }
  function preset(headers, key) {
    var pr = D.csvPresets && D.csvPresets.hasOwnProperty(key) ? D.csvPresets[key] : null;
    if (!pr) { var g0 = guess(headers); return [g0[0], g0[1], false]; }
    var h = headers.map(function (x) { return x.trim().toLowerCase(); }), pnl = -1, fee = -1, i;
    function has(x, ks) { return ks.some(function (k) { return x.indexOf(k) >= 0; }); }
    for (i = 0; i < h.length; i++) if (has(h[i], pr.pnl)) { pnl = i; break; }
    if (pnl < 0) { var g1 = guess(headers); return [g1[0], g1[1], false]; }
    if (pr.fee.length) for (i = 0; i < h.length; i++) if (i !== pnl && h[i].indexOf("pnl") < 0 && has(h[i], pr.fee)) { fee = i; break; }
    return [pnl, fee, true];
  }
  function sumCSV(rows, col, feecol) {
    var g = 0, l = 0, f = 0, used = 0, skipped = 0;
    for (var j = 1; j < rows.length; j++) {
      var row = rows[j], v = (col >= 0 && col < row.length) ? csvNum(row[col]) : null;
      if (v === null) { skipped++; continue; }
      used++;
      if (v > 0) g += v; else l += -v;
      if (feecol >= 0 && feecol < row.length) { var fv = csvNum(row[feecol]); if (fv !== null) f += Math.abs(fv); }
    }
    return {gains: r2(g), losses: r2(l), fees: r2(f), used: used, skipped: skipped};
  }
  window.PT_compute = compute; window.PT_money = money; window.PT_summary = function (r) { return summary(r, D.checkedText); };
  window.PT_parseCSV = parseCSV; window.PT_guess = guess; window.PT_preset = preset; window.PT_sumCSV = sumCSV;

  var root = document.querySelector("[data-calc]"); if (!root) return;
  function el(id) { return document.getElementById(id); }
  function val(id) { var e = el(id); return e ? e.value : ""; }
  function state() {
    return {status: val("t-status"), other: val("t-other"), itemized: val("t-itemized"), gains: val("t-gains"), losses: val("t-losses"), fees: val("t-fees"),
            treatment: val("t-treatment"), stateRate: val("t-state"), paid: val("t-paid")};
  }
  function setText(id, t) { var e = el(id); if (e) e.textContent = t; }
  function render() {
    var r = compute(state());
    setText("o-fed", money(r.fed)); setText("o-state", money(r.state)); setText("o-total", money(r.total)); setText("o-remaining", money(r.remaining));
    setText("o-ti", money(r.ti0) + " / " + money(r.ti1)); setText("o-tax", money(r.tax0) + " / " + money(r.tax1)); setText("o-treat", r.treatment);
    var nl = el("o-notes"); while (nl.firstChild) nl.removeChild(nl.firstChild);
    r.notes.forEach(function (n) { var li = document.createElement("li"); li.textContent = n; nl.appendChild(li); });
    setText("o-summary", summary(r, D.checkedText));
  }
  root.addEventListener("input", render); root.addEventListener("change", render);

  // CSV: read locally with FileReader; nothing is uploaded or stored.
  var rows = null;
  function fillSelect(sel, headers, chosen, allowNone) {
    while (sel.firstChild) sel.removeChild(sel.firstChild);
    if (allowNone) { var o0 = document.createElement("option"); o0.value = "-1"; o0.textContent = "(none)"; sel.appendChild(o0); }
    headers.forEach(function (h, i) { var o = document.createElement("option"); o.value = String(i); o.textContent = h.trim() || ("Column " + (i + 1)); sel.appendChild(o); });
    sel.value = String(chosen);
  }
  var presetNote = "";
  function choose() {
    if (!rows) return;
    var key = val("csv-preset") || "auto", gs, matched = true;
    if (key === "auto") { gs = guess(rows[0]); } else { var ps = preset(rows[0], key); gs = [ps[0], ps[1]]; matched = ps[2]; }
    presetNote = matched ? "" : " No column with that preset's header name was found, so the automatic guess was used.";
    fillSelect(el("csv-col"), rows[0], gs[0] < 0 ? 0 : gs[0], false); fillSelect(el("csv-fee"), rows[0], gs[1], true);
  }
  function applyCSV() {
    if (!rows) return;
    var res = sumCSV(rows, parseInt(val("csv-col"), 10), parseInt(val("csv-fee"), 10));
    el("t-gains").value = String(res.gains); el("t-losses").value = String(res.losses); el("t-fees").value = res.fees ? String(res.fees) : "";
    setText("csv-status", "Read " + res.used + " row" + (res.used === 1 ? "" : "s") + " with a number in the chosen column (" + res.skipped + " skipped). Gains " + money(res.gains) + ", losses " + money(res.losses) + ", fees " + money(res.fees) + ". The totals above were filled in; check them against your statement." + presetNote);
    render();
  }
  var file = el("csv-file");
  if (file) file.addEventListener("change", function () {
    var f = file.files && file.files[0]; if (!f) return;
    if (f.size > 20 * 1024 * 1024) { setText("csv-status", "That file is larger than 20 MB; enter totals by hand instead."); return; }
    var fr = new FileReader();
    fr.onload = function () {
      rows = parseCSV(String(fr.result || ""));
      if (rows.length < 2) { setText("csv-status", "No data rows found. Expecting a header row and one row per trade or settlement."); el("csv-map").hidden = true; rows = null; return; }
      choose();
      el("csv-map").hidden = false; applyCSV();
    };
    fr.onerror = function () { setText("csv-status", "Couldn't read that file."); };
    fr.readAsText(f);
  });
  ["csv-col", "csv-fee"].forEach(function (id) { var e = el(id); if (e) e.addEventListener("change", function (ev) { ev.stopPropagation(); applyCSV(); }); });
  var cp = el("csv-preset"); if (cp) cp.addEventListener("change", function (ev) { ev.stopPropagation(); if (rows) { choose(); applyCSV(); } });
  // Download the summary text as a file, generated in this tab (Blob); nothing is sent anywhere.
  var dl = el("btn-download");
  if (dl) dl.addEventListener("click", function () {
    var blob = new Blob([el("o-summary").textContent + "\n"], {type: "text/plain;charset=utf-8"});
    var url = URL.createObjectURL(blob), a = document.createElement("a");
    a.href = url; a.download = "prediction-tax-estimate-summary.txt"; document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  });
  // ?state=pa pre-fills the optional state-rate field from the state-rate reference pages. Read once from the address; nothing is stored.
  (function () {
    var m = /[?&]state=([a-z]{2})(?:&|#|$)/.exec(window.location.search || "");
    if (!m || !D.stateRates || !D.stateRates.hasOwnProperty(m[1])) return;
    var sr = D.stateRates[m[1]], fld = el("t-state"); if (!fld) return;
    fld.value = String(sr.rate); setText("state-note", sr.name + " rate of " + sr.rate + "% filled in from our " + sr.name + " page. Change it any time.");
  })();
  var pr = el("btn-print"); if (pr) pr.addEventListener("click", function () { window.print(); });
  render(); root.setAttribute("data-ready", "1");
})();
