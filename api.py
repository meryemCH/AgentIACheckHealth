from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from main import run_agent
from tools.config import SYSTEM_PROMPT
from monitoring import get_aggregates, get_records

load_dotenv()

app = FastAPI()

conversation = [{"role": "system", "content": SYSTEM_PROMPT}]


class Question(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(question: Question):
    try:
        reponse = run_agent(question.message, conversation)
        return {"reponse": reponse}
    except Exception as e:
        return JSONResponse(status_code=500, content={"erreur": str(e)})


@app.get("/metrics", response_class=HTMLResponse)
def metrics():
    agg     = get_aggregates()
    records = get_records()

    # --- KPIs statiques (définis à la conception) ---
    kpis = [
        {
            "name":    "Taux résolution auto",
            "definition": "% de requêtes résolues sans erreur",
            "measure": "requêtes sans erreur / total × 100",
            "target":  "≥ 90 %",
            "current": f"{agg['auto_resolution_rate']} %",
        },
        {
            "name":    "Temps moyen de traitement",
            "definition": "Durée moyenne d'une requête (secondes)",
            "measure": "moyenne des durées enregistrées",
            "target":  "< 5 s",
            "current": f"{agg['avg_duration_s']} s",
        },
        {
            "name":    "Taux d'erreur",
            "definition": "% de requêtes ayant levé une exception",
            "measure": "erreurs / total × 100",
            "target":  "< 5 %",
            "current": f"{agg['error_rate']} %",
        },
        {
            "name":    "Coût par transaction",
            "definition": "Coût API moyen par requête (€)",
            "measure": "coût total / nombre de requêtes",
            "target":  "< 0.05 €",
            "current": f"{agg['avg_cost_eur']} €",
        },
        {
            "name":    "Volume total de requêtes",
            "definition": "Nombre total de requêtes traitées depuis le démarrage",
            "measure": "comptage des enregistrements",
            "target":  "—",
            "current": str(agg["total_requests"]),
        },
    ]

    # --- ROI ---
    volume_jour       = 15
    temps_min         = 15
    cout_horaire      = 35
    cout_sans_agent   = volume_jour * (temps_min / 60) * cout_horaire
    taux_auto         = 70
    economie          = cout_sans_agent * taux_auto / 100
    cout_llm          = 5
    cout_hebergement  = 1
    cout_agent        = cout_llm + cout_hebergement
    roi               = round((economie - cout_agent) / cout_agent * 100, 1)

    # --- Lignes du tableau des requêtes ---
    rows_html = ""
    for r in reversed(records[-50:]):  # 50 dernières, plus récentes en premier
        err_cell  = f'<span style="color:#e74c3c">{r["error"]}</span>' if r["error"] else '<span style="color:#2ecc71">—</span>'
        rows_html += f"""
        <tr>
          <td>{r['timestamp']}</td>
          <td style="max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{r['question']}</td>
          <td>{r['duration_s']} s</td>
          <td>{r['total_tokens']}</td>
          <td>{r['cost_eur']} €</td>
          <td>{err_cell}</td>
        </tr>"""

    kpi_rows_html = ""
    for k in kpis:
        kpi_rows_html += f"""
        <tr>
          <td><strong>{k['name']}</strong></td>
          <td>{k['definition']}</td>
          <td>{k['measure']}</td>
          <td>{k['target']}</td>
          <td><strong>{k['current']}</strong></td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dashboard — Agent de supervision IT</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Segoe UI', sans-serif; background: #0f1117; color: #e0e0e0; padding: 24px; }}
    h1   {{ font-size: 1.6rem; margin-bottom: 4px; color: #ffffff; }}
    .subtitle {{ color: #888; font-size: 0.9rem; margin-bottom: 28px; }}
    h2   {{ font-size: 1.1rem; margin: 28px 0 12px; color: #a0c4ff; border-left: 3px solid #a0c4ff; padding-left: 10px; }}
    .cards {{ display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 28px; }}
    .card {{
      background: #1a1d27; border-radius: 10px; padding: 18px 22px;
      min-width: 160px; flex: 1;
    }}
    .card .label {{ font-size: 0.78rem; color: #888; margin-bottom: 6px; text-transform: uppercase; letter-spacing: .05em; }}
    .card .value {{ font-size: 1.7rem; font-weight: 700; color: #ffffff; }}
    .card .value.ok  {{ color: #2ecc71; }}
    .card .value.warn {{ color: #f39c12; }}
    .card .value.bad  {{ color: #e74c3c; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    thead th {{ background: #1a1d27; color: #a0c4ff; padding: 10px 12px; text-align: left; }}
    tbody tr:nth-child(odd)  {{ background: #13151f; }}
    tbody tr:nth-child(even) {{ background: #1a1d27; }}
    tbody td {{ padding: 9px 12px; vertical-align: top; }}
    .section {{ margin-bottom: 36px; }}
    .roi-box {{
      background: #1a1d27; border-radius: 10px; padding: 20px 24px;
      display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px;
    }}
    .roi-col h3 {{ font-size: 0.85rem; color: #a0c4ff; margin-bottom: 12px; text-transform: uppercase; letter-spacing: .05em; }}
    .roi-col p  {{ font-size: 0.88rem; color: #ccc; margin-bottom: 6px; }}
    .roi-result {{
      grid-column: 1 / -1; text-align: center;
      font-size: 1.3rem; color: #2ecc71; font-weight: 700;
      border-top: 1px solid #333; padding-top: 16px; margin-top: 6px;
    }}
  </style>
</head>
<body>
  <h1>Dashboard — Agent de supervision IT</h1>
  <p class="subtitle">Services supervisés : HIVE · HBASE · YARN · RANGER · IMPALA</p>

  <!-- Cartes agrégats -->
  <h2>Métriques temps réel</h2>
  <div class="cards">
    <div class="card">
      <div class="label">Requêtes totales</div>
      <div class="value">{agg['total_requests']}</div>
    </div>
    <div class="card">
      <div class="label">Résolues</div>
      <div class="value ok">{agg['resolved']}</div>
    </div>
    <div class="card">
      <div class="label">Erreurs</div>
      <div class="value {'bad' if agg['errors'] > 0 else 'ok'}">{agg['errors']}</div>
    </div>
    <div class="card">
      <div class="label">Taux résolution auto</div>
      <div class="value {'ok' if agg['auto_resolution_rate'] >= 90 else 'warn'}">{agg['auto_resolution_rate']} %</div>
    </div>
    <div class="card">
      <div class="label">Durée moyenne</div>
      <div class="value {'ok' if agg['avg_duration_s'] < 5 else 'warn'}">{agg['avg_duration_s']} s</div>
    </div>
    <div class="card">
      <div class="label">Coût moyen / requête</div>
      <div class="value">{agg['avg_cost_eur']} €</div>
    </div>
    <div class="card">
      <div class="label">Coût total cumulé</div>
      <div class="value">{agg['total_cost_eur']} €</div>
    </div>
    <div class="card">
      <div class="label">Tokens consommés</div>
      <div class="value">{agg['total_tokens']}</div>
    </div>
  </div>

  <!-- Tableau des KPIs -->
  <div class="section">
    <h2>KPIs</h2>
    <table>
      <thead>
        <tr>
          <th>KPI</th>
          <th>Définition</th>
          <th>Comment mesurer</th>
          <th>Cible</th>
          <th>Valeur actuelle</th>
        </tr>
      </thead>
      <tbody>
        {kpi_rows_html}
      </tbody>
    </table>
  </div>

  <!-- ROI -->
  <div class="section">
    <h2>Calcul du ROI</h2>
    <div class="roi-box">
      <div class="roi-col">
        <h3>Sans agent</h3>
        <p>Volume : <strong>{volume_jour} incidents / jour</strong></p>
        <p>Temps moyen : <strong>{temps_min} min / incident</strong></p>
        <p>Coût horaire : <strong>{cout_horaire} € / h</strong></p>
        <p>Coût quotidien : <strong>{cout_sans_agent:.2f} € / jour</strong></p>
      </div>
      <div class="roi-col">
        <h3>Avec agent</h3>
        <p>Taux d'automatisation : <strong>{taux_auto} %</strong></p>
        <p>Économie quotidienne : <strong>{economie:.2f} € / jour</strong></p>
      </div>
      <div class="roi-col">
        <h3>Coûts de l'agent</h3>
        <p>API LLM : <strong>{cout_llm} € / jour</strong></p>
        <p>Hébergement : <strong>{cout_hebergement} € / jour</strong></p>
        <p>Total agent : <strong>{cout_agent} € / jour</strong></p>
      </div>
      <div class="roi-result">
        ROI = ({economie:.2f} − {cout_agent}) / {cout_agent} × 100 = <span style="font-size:1.6rem">{roi} %</span>
      </div>
    </div>
  </div>

  <!-- Historique des requêtes -->
  <div class="section">
    <h2>Historique des 50 dernières requêtes</h2>
    <table>
      <thead>
        <tr>
          <th>Horodatage</th>
          <th>Question</th>
          <th>Durée</th>
          <th>Tokens</th>
          <th>Coût</th>
          <th>Erreur</th>
        </tr>
      </thead>
      <tbody>
        {"<tr><td colspan='6' style='text-align:center;color:#888;padding:20px'>Aucune requête enregistrée pour le moment.</td></tr>" if not records else rows_html}
      </tbody>
    </table>
  </div>
</body>
</html>"""

    return HTMLResponse(content=html)

