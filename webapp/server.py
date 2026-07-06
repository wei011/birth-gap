import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from src.data import CITIES
from src.calculator import feasibility, city_compare, counterfactual, compute_child_cost

PORT = 8087


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False, indent=2).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, html):
        body = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)

        def q(key, default=None):
            vals = qs.get(key, [])
            return vals[0] if vals else default

        if parsed.path == "/":
            self.send_html(INDEX_HTML)

        elif parsed.path == "/api/meta":
            self.send_json({
                "cities": list(CITIES.keys()),
                "city_tiers": {c: CITIES[c]["tier"] for c in CITIES},
            })

        elif parsed.path == "/api/analyze":
            city = q("city", "北京")
            try:
                income = int(q("income", "8000"))
                savings = int(q("savings", "100000"))
                children = int(q("children", "1"))
            except ValueError:
                self.send_json({"error": "invalid params"}, 400)
                return
            if city not in CITIES:
                self.send_json({"error": f"unknown city: {city}"}, 400)
                return
            result = feasibility(city, income, savings, children)
            self.send_json(result)

        elif parsed.path == "/api/compare":
            try:
                income = int(q("income", "8000"))
                savings = int(q("savings", "100000"))
            except ValueError:
                self.send_json({"error": "invalid params"}, 400)
                return
            result = city_compare(income, savings)
            self.send_json([{"city": c, **v} for c, v in result])

        elif parsed.path == "/api/counterfactual":
            city = q("city", "北京")
            try:
                income = int(q("income", "8000"))
                savings = int(q("savings", "100000"))
            except ValueError:
                self.send_json({"error": "invalid params"}, 400)
                return
            if city not in CITIES:
                self.send_json({"error": f"unknown city"}, 400)
                return
            self.send_json(counterfactual(city, income, savings))

        else:
            self.send_json({"error": "not found"}, 404)


INDEX_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>生育鸿沟计算器</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'PingFang SC','Microsoft YaHei',sans-serif;background:#0d1117;color:#e6edf3;min-height:100vh}
.header{background:linear-gradient(135deg,#1a1f2e,#0d1117);padding:32px 24px 24px;border-bottom:1px solid #21262d}
h1{font-size:22px;font-weight:900;color:#fff}h1 span{color:#f9a825}
.sub{font-size:13px;color:#8b949e;margin-top:6px}
.container{max-width:860px;margin:0 auto;padding:24px 16px}
.card{background:#161b22;border:1px solid #21262d;border-radius:12px;padding:20px;margin-bottom:16px}
.card-title{font-size:13px;color:#8b949e;letter-spacing:1px;text-transform:uppercase;margin-bottom:14px}
.form-row{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end}
.form-group{display:flex;flex-direction:column;gap:6px;flex:1;min-width:140px}
label{font-size:12px;color:#8b949e}
select,input{background:#0d1117;border:1px solid #30363d;color:#e6edf3;padding:8px 12px;border-radius:8px;font-size:14px;width:100%}
select:focus,input:focus{outline:none;border-color:#58a6ff}
.btn{background:linear-gradient(135deg,#1f6feb,#388bfd);color:#fff;border:none;padding:10px 24px;
  border-radius:8px;font-size:14px;font-weight:600;cursor:pointer;white-space:nowrap}
.btn:hover{opacity:.9}
.score-box{display:flex;align-items:center;gap:20px;padding:16px;background:#0d1117;border-radius:10px;margin-bottom:16px}
.score-num{font-size:52px;font-weight:900;line-height:1}
.score-info{flex:1}
.grade{font-size:20px;font-weight:700;margin-bottom:4px}
.verdict{font-size:14px;color:#8b949e}
.stages{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px;margin-top:12px}
.stage-item{background:#0d1117;border-radius:8px;padding:12px}
.stage-name{font-size:11px;color:#8b949e;margin-bottom:4px}
.stage-val{font-size:18px;font-weight:700;color:#f9a825}
.stage-sub{font-size:11px;color:#8b949e;margin-top:2px}
.gap-box{background:linear-gradient(135deg,rgba(239,83,80,.12),rgba(239,83,80,.06));
  border:1px solid rgba(239,83,80,.3);border-radius:10px;padding:16px;margin-top:12px;text-align:center}
.gap-num{font-size:36px;font-weight:900;color:#ef5350}
.gap-label{font-size:13px;color:#8b949e;margin-top:4px}
.cf-row{display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid #21262d}
.cf-row:last-child{border:none}
.cf-name{flex:1;font-size:14px}
.cf-delta{font-size:16px;font-weight:700;width:60px;text-align:right}
.cf-note{font-size:12px;color:#8b949e;flex:1.5}
.compare-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}
.compare-card{background:#0d1117;border-radius:8px;padding:12px;border-left:3px solid}
.compare-city{font-size:13px;font-weight:600;margin-bottom:6px}
.compare-score{font-size:22px;font-weight:900}
.compare-cost{font-size:12px;color:#8b949e;margin-top:4px}
.hidden{display:none}
.loading{color:#8b949e;font-size:14px;padding:12px 0}
</style>
</head>
<body>
<div class="header">
  <div style="max-width:860px;margin:0 auto">
    <h1>生育鸿沟计算器 <span>Birth Gap</span></h1>
    <div class="sub">在中国，养一个孩子到18岁要多少钱？你现在能负担得起吗？</div>
  </div>
</div>
<div class="container">

  <!-- 输入区 -->
  <div class="card">
    <div class="card-title">输入你的情况</div>
    <div class="form-row">
      <div class="form-group">
        <label>所在城市</label>
        <select id="city"></select>
      </div>
      <div class="form-group">
        <label>家庭月收入（元）</label>
        <input id="income" type="number" value="8000" min="1000" step="500"/>
      </div>
      <div class="form-group">
        <label>现有储蓄（元）</label>
        <input id="savings" type="number" value="100000" min="0" step="10000"/>
      </div>
      <div class="form-group">
        <label>计划孩子数量</label>
        <select id="children">
          <option value="1">1个</option>
          <option value="2">2个</option>
          <option value="3">3个</option>
        </select>
      </div>
      <button class="btn" onclick="analyze()">开始计算</button>
    </div>
  </div>

  <!-- 结果区 -->
  <div id="result" class="hidden">

    <!-- 可行性评分 -->
    <div class="card">
      <div class="card-title">生育可行性评分</div>
      <div class="score-box">
        <div class="score-num" id="score-num">--</div>
        <div class="score-info">
          <div class="grade" id="grade">--</div>
          <div class="verdict" id="verdict">--</div>
        </div>
      </div>
      <div style="display:flex;gap:24px;font-size:13px;color:#8b949e">
        <span>年均养育成本占收入：<b id="ratio" style="color:#e6edf3"></b></span>
        <span>总成本相当于不吃不喝：<b id="burden" style="color:#f9a825"></b></span>
        <span>还需攒钱：<b id="months" style="color:#e6edf3"></b></span>
      </div>
    </div>

    <!-- 成本拆解 -->
    <div class="card">
      <div class="card-title">养育成本拆解（到22岁）</div>
      <div class="stages" id="stages"></div>
      <div style="margin-top:14px;display:flex;gap:16px;font-size:13px">
        <span>0-18岁合计：<b id="total18" style="color:#f9a825;font-size:18px"></b></span>
        <span>0-22岁合计：<b id="total22" style="color:#ef5350;font-size:18px"></b></span>
        <span>政府补贴：<b id="subsidy" style="color:#56d364"></b></span>
        <span>净支出（22岁）：<b id="net22" style="color:#ff7b72"></b></span>
      </div>
    </div>

    <!-- 鸿沟对比 -->
    <div class="card">
      <div class="card-title">生育鸿沟：你 vs 百亿富豪</div>
      <div class="gap-box">
        <div class="gap-num" id="gap-num">--</div>
        <div class="gap-label" id="gap-label">富豪可以养你<b>X</b>倍数量的孩子</div>
      </div>
      <div style="margin-top:12px;font-size:13px;color:#8b949e;line-height:1.8">
        按美国代孕一个孩子约150,000美元（约108万元）计算，
        百亿富豪可以负担约 <b id="xu-can" style="color:#ef5350"></b> 个孩子。
        <br>你在<span id="your-city2"></span>的养育净成本约
        <b id="your-net" style="color:#e6edf3"></b>，
        财富差距即生育能力差距。
      </div>
    </div>

    <!-- 反事实模拟 -->
    <div class="card">
      <div class="card-title">如果政策或收入改变——可行性会提升多少？</div>
      <div id="cf-list"></div>
    </div>

  </div>

  <!-- 城市对比 -->
  <div class="card">
    <div class="card-title" style="display:flex;justify-content:space-between;align-items:center">
      <span>城市横向对比（相同月收入）</span>
      <button class="btn" style="padding:6px 14px;font-size:12px" onclick="compare()">对比所有城市</button>
    </div>
    <div id="compare-result"><div class="loading">点击"对比所有城市"查看，以你输入的收入为基准</div></div>
  </div>

</div>

<script>
async function loadMeta() {
  const r = await fetch('/api/meta');
  const d = await r.json();
  const sel = document.getElementById('city');
  d.cities.forEach(c => {
    const opt = document.createElement('option');
    opt.value = c; opt.textContent = c;
    if (c === '北京') opt.selected = true;
    sel.appendChild(opt);
  });
}

function fmt(n) {
  if (n >= 10000) return (n/10000).toFixed(1) + '万';
  return n.toLocaleString() + '元';
}

function scoreColor(s) {
  if (s >= 75) return '#56d364';
  if (s >= 55) return '#f9a825';
  if (s >= 35) return '#ff7b72';
  return '#ef5350';
}

async function analyze() {
  const city = document.getElementById('city').value;
  const income = document.getElementById('income').value;
  const savings = document.getElementById('savings').value;
  const children = document.getElementById('children').value;

  const r = await fetch(`/api/analyze?city=${encodeURIComponent(city)}&income=${income}&savings=${savings}&children=${children}`);
  const d = await r.json();

  document.getElementById('result').classList.remove('hidden');

  const sc = d.score;
  const sn = document.getElementById('score-num');
  sn.textContent = sc;
  sn.style.color = scoreColor(sc);
  document.getElementById('grade').textContent = `等级 ${d.grade}`;
  document.getElementById('grade').style.color = scoreColor(sc);
  document.getElementById('verdict').textContent = d.verdict;
  document.getElementById('ratio').textContent = (d.income_ratio * 100).toFixed(1) + '%';
  document.getElementById('burden').textContent = d.burden_years + '年';
  document.getElementById('months').textContent = d.months_to_save > 0 ? d.months_to_save.toFixed(0) + '个月' : '已足够';

  const stageNames = {
    birth: '生育成本', age_0_3: '0-3岁', age_3_6: '3-6岁',
    age_6_12: '6-12岁', age_12_18: '12-18岁', age_18_22: '18-22岁', daily_0_18: '日常支出(0-18)'
  };
  const stageColors = {
    birth:'#79c0ff', age_0_3:'#a5d6a7', age_3_6:'#ffe082',
    age_6_12:'#ffcc80', age_12_18:'#ef9a9a', age_18_22:'#ce93d8', daily_0_18:'#8b949e'
  };
  const stages = d.cost.stages;
  document.getElementById('stages').innerHTML = Object.entries(stageNames).map(([k,name]) => `
    <div class="stage-item">
      <div class="stage-name">${name}</div>
      <div class="stage-val" style="color:${stageColors[k]}">${fmt(stages[k])}</div>
    </div>`).join('');

  document.getElementById('total18').textContent = fmt(d.cost.total_to_18);
  document.getElementById('total22').textContent = fmt(d.cost.total_to_22);
  document.getElementById('subsidy').textContent = '-' + fmt(d.cost.subsidy);
  document.getElementById('net22').textContent = fmt(d.cost.net_to_22);

  document.getElementById('gap-num').textContent = d.gap_ratio + '×';
  document.getElementById('gap-label').innerHTML = `财富差距即生育能力差距：富豪可养你 <b>${d.gap_ratio}</b> 倍数量的孩子`;
  document.getElementById('xu-can').textContent = d.xu_bo_can_afford;
  document.getElementById('your-city2').textContent = city;
  document.getElementById('your-net').textContent = fmt(d.cost.net_to_22);

  const cfr = await fetch(`/api/counterfactual?city=${encodeURIComponent(city)}&income=${income}&savings=${savings}`);
  const cf = await cfr.json();
  document.getElementById('cf-list').innerHTML = cf.scenarios.map(s => `
    <div class="cf-row">
      <div class="cf-name">${s.name}</div>
      <div class="cf-delta" style="color:${s.delta>0?'#56d364':'#8b949e'}">
        ${s.delta>0?'+':''}${s.delta}分
      </div>
      <div class="cf-note">${s.note}</div>
      <div style="font-size:13px;color:#8b949e">${s.score.toFixed(0)}分</div>
    </div>`).join('');
}

async function compare() {
  const income = document.getElementById('income').value;
  const savings = document.getElementById('savings').value;
  const r = await fetch(`/api/compare?income=${income}&savings=${savings}`);
  const data = await r.json();
  const tierColors = {1:'#58a6ff',2:'#f9a825',3:'#8b949e'};
  document.getElementById('compare-result').innerHTML =
    '<div class="compare-grid">' +
    data.map(d => `
      <div class="compare-card" style="border-color:${scoreColor(d.score)}">
        <div class="compare-city">${d.city}</div>
        <div class="compare-score" style="color:${scoreColor(d.score)}">${d.score}分</div>
        <div class="compare-cost">养到22岁 ${fmt(d.total_to_22)}</div>
        <div class="compare-cost">负担 ${d.burden_years} 年</div>
        <div class="compare-cost" style="color:${scoreColor(d.score)}">${d.grade} · ${d.verdict}</div>
      </div>`).join('') + '</div>';
}

loadMeta();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    server = HTTPServer(("", PORT), Handler)
    print(f"birth-gap running → http://localhost:{PORT}")
    server.serve_forever()
