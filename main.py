import json
import logging
import time
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
from tools.config import SYSTEM_PROMPT
from tools.check_health import check_health
from tools.query_db import query_db
from monitoring import record_request

# Configuration des logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s — %(message)s"
)
logger = logging.getLogger("main")

# Définition des outils pour OpenAI
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_health",
            "description": "Vérifie l'état de santé (OK ou KO) d'un service ou de tous les services supervisés (HIVE, HBASE, YARN, RANGER, IMPALA).",
            "parameters": {
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "Nom du service à vérifier. Laisser vide pour vérifier tous les services."
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_db",
            "description": "Interroge la base de données des services supervisés pour obtenir leurs informations (composants, description).",
            "parameters": {
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "Nom du service à interroger. Laisser vide pour tous les services."
                    }
                },
                "required": []
            }
        }
    }
]

GREEN  = "\033[92m"
RED    = "\033[91m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def display_health_table(result):
    """Affiche le résultat de check_health en tableau coloré."""
    rows = result if isinstance(result, list) else [result]
    col_service = 10
    col_statut  = 22
    col_ts      = 19
    sep = "+" + "-"*(col_service+2) + "+" + "-"*(col_statut+2) + "+" + "-"*(col_ts+2) + "+"
    print("\n" + sep)
    print(f"| {BOLD}{'SERVICE':<{col_service}}{RESET} | {BOLD}{'STATUT':<{col_statut}}{RESET} | {BOLD}{'HORODATAGE':<{col_ts}}{RESET} |")
    print(sep)
    for row in rows:
        name      = row.get("service", "?")
        status    = row.get("status", "?")
        timestamp = row.get("timestamp", "")
        erreur    = row.get("erreur", "")
        if status == "OK":
            statut_str = f"{GREEN}✔ OK{RESET}"
            padding    = col_statut + len(GREEN) + len(RESET)
        else:
            detail     = f" — {erreur}" if erreur else ""
            statut_str = f"{RED}✘ KO{detail}{RESET}"
            padding    = col_statut + len(RED) + len(RESET)
        print(f"| {name:<{col_service}} | {statut_str:<{padding}} | {timestamp:<{col_ts}} |")
    print(sep + "\n")


# Routage des appels d'outils
TOOL_FUNCTIONS = {
    "check_health":    check_health,
    "query_db":        query_db,
    "reponse_directe": None,  # Réponse directe sans outil (géré par finish_reason == "stop")
}

def run_agent(user_message: str, messages: list) -> str:
    if not user_message.strip():
        logger.warning("Message utilisateur vide.")
        return "Erreur : la requête ne peut pas être vide."

    client = OpenAI()
    messages.append({"role": "user", "content": user_message})

    logger.info(f"Message utilisateur : {user_message}")

    max_iterations = 3
    iteration = 0
    start_time = time.time()
    total_prompt_tokens     = 0
    total_completion_tokens = 0

    try:
        while iteration < max_iterations:
            response = client.chat.completions.create(
                model="gpt-4o",
                tools=TOOLS,
                messages=messages,
            )

            # Cumul des tokens
            if response.usage:
                total_prompt_tokens     += response.usage.prompt_tokens
                total_completion_tokens += response.usage.completion_tokens

            iteration += 1
            choice = response.choices[0]
            logger.info(f"Itération {iteration}/{max_iterations} — Finish reason : {choice.finish_reason}")

            # Réponse finale
            if choice.finish_reason == "stop":
                final = choice.message.content
                logger.info(f"Réponse finale : {final}")
                messages.append({"role": "assistant", "content": final})
                print("\n" + "="*50)
                print(final)
                print("="*50)
                record_request(
                    question=user_message,
                    duration=time.time() - start_time,
                    prompt_tokens=total_prompt_tokens,
                    completion_tokens=total_completion_tokens,
                )
                return final

            # Appel d'outils
            if choice.finish_reason == "tool_calls":
                messages.append(choice.message)

                for tool_call in choice.message.tool_calls:
                    tool_name  = tool_call.function.name
                    tool_input = json.loads(tool_call.function.arguments)
                    logger.info(f"Outil appelé : {tool_name} | Paramètres : {tool_input}")

                    fn = TOOL_FUNCTIONS.get(tool_name)
                    result = fn(**tool_input) if fn else {"error": f"Outil '{tool_name}' introuvable."}
                    logger.info(f"Résultat de l'outil {tool_name} : {result}")

                    if tool_name == "check_health" and "error" not in result:
                        display_health_table(result)

                    messages.append({
                        "role":         "tool",
                        "tool_call_id": tool_call.id,
                        "content":      json.dumps(result, ensure_ascii=False),
                    })

        msg = "Erreur : nombre maximum d'itérations atteint sans réponse finale."
        logger.warning(msg)
        record_request(
            question=user_message,
            duration=time.time() - start_time,
            prompt_tokens=total_prompt_tokens,
            completion_tokens=total_completion_tokens,
            error=msg,
        )
        return msg

    except Exception as exc:
        err_msg = str(exc)
        record_request(
            question=user_message,
            duration=time.time() - start_time,
            prompt_tokens=total_prompt_tokens,
            completion_tokens=total_completion_tokens,
            error=err_msg,
        )
        raise


if __name__ == "__main__":
    print("=" * 50)
    print("Agent de supervision IT — HIVE | HBASE | YARN | RANGER | IMPALA")
    print("=" * 50)
    print("\nBonjour ! Comment puis-je vous aider ?\n")
    print("(Tapez 'quitter' pour arrêter)\n")

    conversation = [{"role": "system", "content": SYSTEM_PROMPT}]

    try:
        while True:
            user_input = input("Vous : ").strip()
            if user_input.lower() in ("quitter", "exit", "quit"):
                print("Arrêt de l'agent.")
                break
            if user_input:
                run_agent(user_input, conversation)
    except KeyboardInterrupt:
        print("\nArrêt de l'agent (Ctrl+C).")
