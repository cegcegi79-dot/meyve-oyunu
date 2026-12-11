from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

FRUITS = [
    {"id": "karpuz", "name": "Karpuz", "mult": 5, "emoji": "🍉", "color": "#e74c3c"},
    {"id": "kavun", "name": "Kavun", "mult": 5, "emoji": "🍈", "color": "#2ecc71"},
    {"id": "uzum", "name": "Üzüm", "mult": 5, "emoji": "🍇", "color": "#9b59b6"},
    {"id": "dut", "name": "Dut", "mult": 5, "emoji": "🫐", "color": "#3498db"},
    {"id": "elma", "name": "Elma", "mult": 10, "emoji": "🍏", "color": "#27ae60"},
    {"id": "kayisi", "name": "Kayısı", "mult": 15, "emoji": "🍑", "color": "#f39c12"},
    {"id": "incir", "name": "İncir", "mult": 25, "emoji": "🌰", "color": "#8e44ad"},
    {"id": "kiraz", "name": "Kiraz", "mult": 40, "emoji": "🍒", "color": "#c0392b"},
]
FRUIT_MAP = {fruit["id"]: fruit for fruit in FRUITS}
MAX_HISTORY = 10
history = ["uzum", "kavun", "uzum", "kavun", "kavun", "dut"]
round_counter = len(history)


def calculate_predictions(hist, total_rounds):
    recent = hist[:MAX_HISTORY]
    n = len(recent)
    inv_weights = {fruit["id"]: 1.0 / fruit["mult"] for fruit in FRUITS}
    total_inv = sum(inv_weights.values())
    base_probs = {fid: weight / total_inv for fid, weight in inv_weights.items()}
    raw_scores = {}

    for idx, fruit in enumerate(FRUITS):
        fid = fruit["id"]
        score = base_probs[fid] * 55.0
        if n:
            if fid in recent:
                last_seen_idx = recent.index(fid)
                count_in_recent = recent.count(fid)
            else:
                last_seen_idx = n + 2
                count_in_recent = 0

            score += (last_seen_idx**0.65) * 4.2
            expected_count = base_probs[fid] * n
            deficit = max(-2.0, min(2.5, expected_count - count_in_recent))
            score += deficit * 5.5
            if fid in recent[:3]:
                score -= 6.5
            if recent[0] == fid:
                score -= 10.0 if fruit["mult"] >= 10 else 6.0

            last_fruit = recent[0]
            follow_hits = 0
            follow_total = 0
            for i in range(n - 1):
                if recent[i + 1] == last_fruit:
                    follow_total += 1
                    if recent[i] == fid:
                        follow_hits += 1
            if follow_total:
                score += (follow_hits / follow_total) * 16.0
            score += ((total_rounds * 7 + idx * 13 + len(last_fruit)) % 9) * 0.85
        raw_scores[fid] = max(score, 1.0)

    min_score = min(raw_scores.values())
    max_score = max(raw_scores.values())
    span = max_score - min_score or 1.0
    results = []
    for fruit in FRUITS:
        normalized = ((raw_scores[fruit["id"]] - min_score) / span) ** 0.85
        results.append({
            "id": fruit["id"],
            "name": fruit["name"],
            "mult": fruit["mult"],
            "emoji": fruit["emoji"],
            "pct": round(45.3 + normalized * 43.2, 1),
        })
    return sorted(results, key=lambda item: item["pct"], reverse=True)


HTML_TEMPLATE = """
<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ceg.tr - Meyve Oyunu</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; padding: 22px; min-height: 100vh; color: #f1f5f9;
      font: 16px/1.45 system-ui, sans-serif;
      background: radial-gradient(circle at top, #172338, #0b111e 70%);
    }
    button { font: inherit; }
    .container { width: min(920px, 100%); margin: auto; }
    header { text-align: center; margin-bottom: 20px; }
    h1 { margin: 0; color: #facc15; font-size: clamp(2rem, 7vw, 2.8rem); }
    header p { margin: 4px; color: #cbd5e1; letter-spacing: 1.5px; font-size: .82rem; }
    .layout { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 14px; }
    .panel {
      padding: 15px; border: 1px solid #293852; border-radius: 14px;
      background: rgba(20, 30, 48, .92); box-shadow: 0 10px 25px #0005;
    }
    h2 { margin: 0 0 12px; font-size: .9rem; }
    #history { list-style: none; padding: 0; margin: 0 0 12px; min-height: 100px; }
    #history li { padding: 6px 8px; margin-bottom: 4px; border-radius: 7px; background: #0f172aa6; }
    .controls { display: flex; gap: 7px; }
    .controls button, .fruit {
      border: 0; color: white; font-weight: 700; cursor: pointer; border-radius: 9px;
    }
    .controls button { flex: 1; padding: 8px 5px; background: #334155; }
    .controls .reset { background: #b91c1c; }
    .card {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      margin: 8px 0; padding: 12px; border: 1px solid #334155; border-radius: 11px;
      background: #0f172abf;
    }
    .card:first-of-type { border: 2px solid #facc15; }
    .label { color: #94a3b8; font-size: .72rem; font-weight: 700; }
    .name { font-weight: 800; }
    .mult { color: #94a3b8; font-size: .8rem; }
    .pct { color: #facc15; font-weight: 800; white-space: nowrap; }
    .scores { margin-top: 12px; padding: 12px; border: 1px solid #293852; border-radius: 10px; }
    #all-scores { display: grid; grid-template-columns: 1fr 1fr; gap: 5px 14px; }
    .score-row { display: flex; justify-content: space-between; gap: 8px; border-bottom: 1px solid #33415580; font-size: .85rem; }
    .score-val { color: #facc15; }
    .fruits { display: grid; grid-template-columns: repeat(8, 1fr); gap: 9px; margin-top: 14px; }
    .fruit { display: flex; flex-direction: column; align-items: center; gap: 3px; padding: 10px 5px; box-shadow: 0 6px 15px #0005; }
    .fruit:hover { filter: brightness(1.12); transform: translateY(-2px); }
    .emoji { font-size: 1.7rem; }
    .fmult { padding: 1px 7px; border-radius: 999px; background: #0004; font-size: .7rem; }
    @media (max-width: 740px) {
      body { padding: 14px; }
      .layout { grid-template-columns: 1fr; }
      .fruits { grid-template-columns: repeat(4, 1fr); }
    }
  </style>
</head>
<body>
<main class="container">
  <header><h1>ceg.tr</h1><p>GELİŞMİŞ TAHMİN MOTORU V3 · MEYVE OYUNU</p></header>
  <div class="layout">
    <section class="panel">
      <h2>🕒 SON 10 SONUÇ (<span id="hist-count">0</span>/10)</h2>
      <ul id="history"></ul>
      <div class="controls">
        <button onclick="undoLast()">↩️ Geri Al</button>
        <button class="reset" onclick="resetHistory()">🔄 Sıfırla</button>
      </div>
    </section>
    <section class="panel">
      <h2>🎯 STRATEJİK TAHMİNLER</h2>
      <div id="top-picks"></div>
      <div class="scores"><h2>📊 TÜM SKORLAR</h2><div id="all-scores"></div></div>
    </section>
  </div>
  <section class="fruits">
    {% for f in fruits %}
    <button class="fruit" style="background: {{ f.color }}" onclick="addResult('{{ f.id }}')">
      <span class="emoji">{{ f.emoji }}</span><span>{{ f.name }}</span><span class="fmult">{{ f.mult }} kat</span>
    </button>
    {% endfor %}
  </section>
</main>
<script>
  async function send(path, options) {
    const response = await fetch(path, options);
    if (!response.ok) throw new Error("İstek başarısız oldu.");
    renderState(await response.json());
  }
  function renderState(data) {
    document.getElementById("hist-count").textContent = data.history.length;
    const historyList = document.getElementById("history");
    historyList.replaceChildren(...data.history.map((item, index) => {
      const li = document.createElement("li");
      li.textContent = `${index === 0 ? "🆕 " : ""}${item.emoji} ${item.name} · ${item.mult}x`;
      return li;
    }));

    const picks = document.getElementById("top-picks");
    picks.replaceChildren(...data.predictions.slice(0, 3).map((item, index) => {
      const card = document.createElement("div");
      card.className = "card";
      const info = document.createElement("div");
      const label = document.createElement("div");
      label.className = "label";
      label.textContent = ["🏆 ANA TERCİH", "📈 DESTEK", "🎲 SÜRPRİZ"][index];
      const name = document.createElement("div");
      name.className = "name";
      name.textContent = `${item.emoji} ${item.name} (${item.mult} kat)`;
      info.append(label, name);
      const pct = document.createElement("div");
      pct.className = "pct";
      pct.textContent = `%${item.pct.toFixed(1)}`;
      card.append(info, pct);
      return card;
    }));

    const scores = document.getElementById("all-scores");
    scores.replaceChildren(...data.predictions.map((item, index) => {
      const row = document.createElement("div");
      row.className = "score-row";
      const label = document.createElement("span");
      label.textContent = `${index + 1}. ${item.emoji} ${item.name}`;
      const value = document.createElement("span");
      value.className = "score-val";
      value.textContent = `%${item.pct.toFixed(1)}`;
      row.append(label, value);
      return row;
    }));
  }
  function addResult(fruitId) {
    return send("/api/add", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({fruit_id: fruitId})
    });
  }
  function undoLast() { return send("/api/undo", {method: "POST"}); }
  function resetHistory() { return send("/api/reset", {method: "POST"}); }
  send("/api/state");
</script>
</body>
</html>
"""


def build_response():
    detailed_history = [
        {
            "id": fid,
            "name": FRUIT_MAP[fid]["name"],
            "emoji": FRUIT_MAP[fid]["emoji"],
            "mult": FRUIT_MAP[fid]["mult"],
        }
        for fid in history[:MAX_HISTORY]
    ]
    return {
        "history": detailed_history,
        "predictions": calculate_predictions(history, round_counter),
    }


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE, fruits=FRUITS)


@app.route("/api/state", methods=["GET"])
def api_state():
    return jsonify(build_response())


@app.route("/api/add", methods=["POST"])
def api_add():
    global round_counter
    data = request.get_json(silent=True) or {}
    fid = data.get("fruit_id")
    if fid in FRUIT_MAP:
        history.insert(0, fid)
        round_counter += 1
        del history[MAX_HISTORY:]
    return jsonify(build_response())


@app.route("/api/undo", methods=["POST"])
def api_undo():
    global round_counter
    if history:
        history.pop(0)
        round_counter = max(0, round_counter - 1)
    return jsonify(build_response())


@app.route("/api/reset", methods=["POST"])
def api_reset():
    global round_counter
    history.clear()
    round_counter = 0
    return jsonify(build_response())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=False)
