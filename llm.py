"""
llm.py — Interface avec l'API Groq (compatible OpenAI), en DEUX étapes :

  1. generer_requete_sql()      -> décide s'il faut du SQL, lequel, et si un
                                    graphique est pertinent. Ne rédige PAS le
                                    commentaire final quand du SQL est produit.
  2. generer_commentaire_final() -> appelée UNIQUEMENT après exécution réelle
                                    de la requête. Rédige le commentaire à
                                    partir des vraies données, pour ne jamais
                                    contredire les chiffres affichés.

Ce découpage corrige le problème d'hallucination où le modèle "devinait" une
réponse en langage naturel avant même de connaître le résultat réel de la
requête (ex: répondre "Oui" à une question de comptage qui retournait 0).
"""

import json
import time
import streamlit as st
from openai import OpenAI, APIError, APITimeoutError, APIConnectionError
from prompts import PROMPT_SQL, PROMPT_COMMENTAIRE

# ==================== CONFIGURATION ====================
MODELE = "openai/gpt-oss-120b"
TEMPERATURE = 0.1
TIMEOUT_SECONDES = 30
NB_TENTATIVES_MAX = 3
DELAI_ENTRE_TENTATIVES = 1.5  # secondes, multiplié à chaque nouvel essai

MESSAGE_ERREUR_DEFAUT = "Désolé, je rencontre un problème technique. Pouvez-vous reformuler votre question ?"
GRAPHIQUES_VALIDES = ("bar", "line", "aucun")


def _obtenir_client() -> OpenAI:
    """Construit le client OpenAI/Groq. Lève une erreur claire si la clé API est absente."""
    if "GROQ_API_KEY" not in st.secrets:
        raise RuntimeError(
            "Clé GROQ_API_KEY absente de secrets.toml. Ajoute-la avant de relancer l'application."
        )
    return OpenAI(
        api_key=st.secrets["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1",
        timeout=TIMEOUT_SECONDES,
    )


def _nettoyer_json_brut(texte: str) -> str:
    """Retire d'éventuelles balises Markdown (```json ... ```) autour du JSON."""
    texte = texte.strip()
    if texte.startswith("```"):
        lignes = texte.split("\n")
        if lignes[0].startswith("```"):
            lignes = lignes[1:]
        if lignes and lignes[-1].strip().startswith("```"):
            lignes = lignes[:-1]
        texte = "\n".join(lignes).strip()
    return texte


def _appel_llm_json(system_prompt: str, messages_utilisateur: list) -> dict:
    """
    Fonction générique : envoie system_prompt + messages_utilisateur à Groq, avec
    retries automatiques, et renvoie un dict JSON. Ne lève jamais d'exception :
    en cas d'échec après plusieurs tentatives, renvoie {"_erreur_technique": "..."}.
    """
    try:
        client = _obtenir_client()
    except RuntimeError as e:
        return {"_erreur_technique": str(e)}

    messages = [{"role": "system", "content": system_prompt}] + messages_utilisateur
    derniere_erreur = None

    for tentative in range(1, NB_TENTATIVES_MAX + 1):
        try:
            response = client.chat.completions.create(
                model=MODELE,
                messages=messages,
                temperature=TEMPERATURE,
                response_format={"type": "json_object"},
            )
            texte_reponse = response.choices[0].message.content
            texte_nettoye = _nettoyer_json_brut(texte_reponse)
            return json.loads(texte_nettoye)

        except (APITimeoutError, APIConnectionError) as e:
            derniere_erreur = f"Problème réseau avec l'API Groq : {e}"
        except APIError as e:
            derniere_erreur = f"Erreur API Groq : {e}"
        except json.JSONDecodeError as e:
            derniere_erreur = f"Le modèle n'a pas renvoyé un JSON valide : {e}"
        except Exception as e:
            derniere_erreur = f"Erreur inattendue : {e}"
            break

        if tentative < NB_TENTATIVES_MAX:
            time.sleep(DELAI_ENTRE_TENTATIVES * tentative)

    return {"_erreur_technique": derniere_erreur}


def generer_requete_sql(messages_historique: list) -> dict:
    """
    ÉTAPE 1 : décide s'il faut une requête SQL et laquelle, à partir de
    l'historique de la conversation.

    Renvoie toujours un dict avec les clés :
      - "sql"         : requête SQL (str) ou None
      - "commentaire" : réponse directe (str) si sql est None, sinon None
      - "graphique"   : "bar" | "line" | "aucun"
      - "_erreur_technique" : présent uniquement en cas d'échec de l'appel LLM
    """
    messages = []
    for msg in messages_historique:
        role = "assistant" if msg["role"] in ("model", "assistant") else msg["role"]
        messages.append({"role": role, "content": str(msg["content"])})

    resultat = _appel_llm_json(PROMPT_SQL, messages)

    if "_erreur_technique" in resultat:
        return {
            "sql": None,
            "commentaire": MESSAGE_ERREUR_DEFAUT,
            "graphique": "aucun",
            "_erreur_technique": resultat["_erreur_technique"],
        }

    sql = resultat.get("sql")
    commentaire = resultat.get("commentaire")
    graphique = resultat.get("graphique", "aucun")
    if graphique not in GRAPHIQUES_VALIDES:
        graphique = "aucun"

    if not sql and (commentaire is None or not str(commentaire).strip()):
        commentaire = "Pouvez-vous préciser votre demande ?"

    return {"sql": sql, "commentaire": commentaire, "graphique": graphique}


def generer_commentaire_final(question: str, requete_sql: str, resultats: list) -> dict:
    """
    ÉTAPE 2 : appelée UNIQUEMENT après exécution réelle de la requête SQL, avec
    les vraies lignes obtenues. Rédige un commentaire qui ne peut jamais les
    contredire.

    `resultats` : liste de dicts (ex: df.to_dict(orient="records")).
    """
    apercu_resultats = resultats[:15]  # inutile d'envoyer 100 lignes pour rédiger une phrase

    contenu_utilisateur = json.dumps({
        "question": question,
        "sql_execute": requete_sql,
        "nombre_total_de_lignes": len(resultats),
        "resultats": apercu_resultats,
    }, ensure_ascii=False, default=str)

    resultat = _appel_llm_json(PROMPT_COMMENTAIRE, [{"role": "user", "content": contenu_utilisateur}])

    if "_erreur_technique" in resultat:
        # Repli sûr : un commentaire neutre plutôt qu'un crash ou une phrase inventée
        return {"commentaire": "Voici les résultats de votre recherche :"}

    commentaire = resultat.get("commentaire")
    if not commentaire or not str(commentaire).strip():
        commentaire = "Voici les résultats de votre recherche :"

    return {"commentaire": commentaire}
