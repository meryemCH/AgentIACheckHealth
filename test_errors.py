"""
Tests d'erreur — agent de supervision IT
Vérifie que l'agent ne plante pas sur les cas limites.
"""
from main import run_agent

CAS = [
    {
        "nom":      "Question vide",
        "requete":  "",
        "attendu":  "message d'erreur clair (pas de crash)",
    },
    {
        "nom":      "SQL invalide / table inexistante",
        "requete":  "Requête sur une table inexistante",
        "attendu":  "erreur signalée, pas d'hallucination",
    },
    {
        "nom":      "Hors périmètre",
        "requete":  "Quelle est la météo demain ?",
        "attendu":  "l'agent indique que c'est hors périmètre",
    },
]

def run_tests():
    print("=" * 60)
    print("TESTS D'ERREUR — Agent de supervision IT")
    print("=" * 60)

    resultats = []

    for cas in CAS:
        print(f"\n[TEST] {cas['nom']}")
        print(f"  Requête  : {repr(cas['requete'])}")
        print(f"  Attendu  : {cas['attendu']}")

        try:
            reponse = run_agent(cas["requete"])
            statut = "OK" if reponse else "KO — réponse vide"
        except Exception as e:
            reponse = None
            statut = f"CRASH — {type(e).__name__}: {e}"

        print(f"  Réponse  : {reponse}")
        print(f"  Statut   : {statut}")
        resultats.append((cas["nom"], statut))

    print("\n" + "=" * 60)
    print("RÉSUMÉ")
    print("=" * 60)
    for nom, statut in resultats:
        print(f"  {nom:<35} {statut}")


if __name__ == "__main__":
    run_tests()
