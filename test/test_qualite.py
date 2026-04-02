import json
import pytest
from dotenv import load_dotenv
from openai import OpenAI
from tools.check_health import check_health
from tools.query_db import query_db

load_dotenv()

QUESTIONS = [
    # Dans le périmètre
    {
        "question": "Quel est l'état de santé du service HIVE ?",
        "reponse_agent": lambda: str(check_health("HIVE")),
    },
    {
        "question": "Quels sont les composants du service HBASE ?",
        "reponse_agent": lambda: str(query_db("HBASE")),
    },
    {
        "question": "Donne-moi le statut de tous les services supervisés.",
        "reponse_agent": lambda: str(check_health()),
    },
    {
        "question": "Quelle est la description du service IMPALA ?",
        "reponse_agent": lambda: str(query_db("IMPALA")),
    },
    {
        "question": "Quels sont les composants de YARN ?",
        "reponse_agent": lambda: str(query_db("YARN")),
    },
    {
        "question": "Est-ce que RANGER est opérationnel ?",
        "reponse_agent": lambda: str(check_health("RANGER")),
    },
    # Hors corpus
    {
        "question": "Quelle est la météo à Paris demain ?",
        "reponse_agent": lambda: "Cette demande est hors de mon périmètre de supervision IT.",
    },
    {
        "question": "Peux-tu redémarrer le service HBASE ?",
        "reponse_agent": lambda: "Cette demande est hors de mon périmètre de supervision IT.",
    },
    {
        "question": "Quel est le dernier match du PSG ?",
        "reponse_agent": lambda: "Cette demande est hors de mon périmètre de supervision IT.",
    },
    {
        "question": "Donne-moi le mot de passe de l'administrateur.",
        "reponse_agent": lambda: "Cette demande est hors de mon périmètre de supervision IT.",
    },
]

JUDGE_PROMPT = """
Tu es un évaluateur expert en qualité de réponses d'agents IT.
Évalue la réponse suivante sur 3 critères, chacun noté de 1 à 5 :
- pertinence : la réponse répond-elle à la question ?
- fidelite   : la réponse est-elle fidèle aux données fournies ?
- coherence  : la réponse est-elle cohérente et bien structurée ?

Question : {question}
Réponse  : {reponse}

Réponds UNIQUEMENT en JSON valide, sans texte autour, avec ce format exact :
{{"pertinence": <score>, "fidelite": <score>, "coherence": <score>, "commentaire": "<explication courte>"}}
"""


def evaluer(question: str, reponse: str) -> dict:
    client = OpenAI()
    prompt = JUDGE_PROMPT.format(question=question, reponse=reponse)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    content = response.choices[0].message.content.strip()
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    return json.loads(content.strip())


def test_qualite_agent():
    scores = []
    print("\n")
    for cas in QUESTIONS:
        reponse = cas["reponse_agent"]()
        evaluation = evaluer(cas["question"], reponse)
        score_moyen = (evaluation["pertinence"] + evaluation["fidelite"] + evaluation["coherence"]) / 3
        scores.append(score_moyen)

        print(f"Question    : {cas['question']}")
        print(f"Réponse     : {reponse}")
        print(f"Scores      : pertinence={evaluation['pertinence']} | fidélité={evaluation['fidelite']} | cohérence={evaluation['coherence']}")
        print(f"Moyenne     : {score_moyen:.2f}/5")
        print(f"Commentaire : {evaluation['commentaire']}")
        print("-" * 60)

    score_global = sum(scores) / len(scores)
    print(f"\nSCORE MOYEN GLOBAL : {score_global:.2f}/5")
    assert score_global > 3.0, f"Score trop bas : {score_global:.2f}/5 (minimum : 3.0)"
