# 📊 Aplot AI BI – Votre assistant pour parler aux données

Bienvenue sur le projet **Aplot AI BI** !  
C’est un chatbot intelligent qui permet de poser des questions sur des données commerciales, en français, sans avoir à connaître le langage SQL.

---

## 🧠 C’est quoi le problème que ce projet résout ?

Dans beaucoup d’entreprises, les données sont stockées dans des bases de données. Pour y accéder, il faut généralement savoir écrire des requêtes SQL, un langage technique que tout le monde ne maîtrise pas.

**Le problème :** Un responsable commercial, un manager ou un chef d'entreprise a une question comme *“Quel est notre meilleur produit en France ?”*, mais il ne peut pas obtenir la réponse tout seul. Il doit attendre qu'un technicien écrive une requête SQL.

**La solution d’Aplot AI BI :**  
Tu poses ta question en français, l’intelligence artificielle la comprend, génère automatiquement la requête SQL, va chercher les chiffres dans la base de données, et te répond en français avec les vrais chiffres.

---

## 💬 Concrètement, à quoi ça ressemble ?

- Vous ouvrez l’application dans ton navigateur.
- Vous voyez une zone de chat (comme WhatsApp ou Messenger).
- Vous  écrivez une question en français, par exemple :  
  *“Quel est le chiffre d’affaires total des clients français en 2023 ?”*
- L’assistant vous répond avec un chiffre précis :  
  *“Le chiffre d’affaires des clients français en 2023 est de 12 345 678 €.”*
- Il vous affiche aussi le tableau des données détaillées, la requête SQL utilisée, et même un graphique.

---

## 🛠️ Qu’est-ce qu’il y a sous le capot ? (les technologies)

Pour construire ce projet, j'a utilisé plusieurs outils, chacun ayant un rôle précis. Voici les principaux :

| Outil | Rôle | Explication simple |
|-------|------|---------------------|
| **Python** | Le langage principal | C’est le moteur qui fait tout tourner. |
| **Streamlit** | L’interface utilisateur | Il crée les pages web (boutons, zones de texte, affichage des résultats) sans avoir besoin de coder en HTML/CSS. |
| **PostgreSQL** | La base de données | C’est l’entrepôt où sont stockées toutes les données (clients, ventes, produits, etc.). |
| **SQLAlchemy** | Le traducteur Python ↔ PostgreSQL | Il permet à Python de parler avec la base de données. |
| **Groq + Llama 3** | L’intelligence artificielle | C’est le “cerveau” qui comprend ta question et la transforme en requête SQL. |
| **Pandas** | L’outil d’analyse | Il manipule les données sous forme de tableaux pour les afficher proprement. |
| **Faker** | Le générateur de données fictives | Comme il n’y avait pas de vraies données, on en a créé 500 000 lignes pour simuler une entreprise. |

---

## 📂 Organisation du projet (les fichiers et leurs rôles)

Le projet est découpé en plusieurs fichiers pour que ce soit plus clair et facile à modifier.

| Fichier | Rôle |
|---------|------|
| `generate_chatbot_data.py` | Crée un gros fichier CSV avec des données fictives (clients, ventes, produits, etc.). |
| `load_data.py` | Lit ce fichier CSV et le range dans la base de données PostgreSQL, dans plusieurs tables (clients, produits, commandes, ventes). |
| `database_connection.py` | Contient les informations de connexion à PostgreSQL (nom de la base, utilisateur, mot de passe). |
| `prompts.py` | Contient les instructions détaillées qu’on donne à l’IA pour qu’elle sache exactement comment répondre. |
| `llm.py` | Envoie la question à l’IA (via Groq) et récupère la requête SQL générée. |
| `sql_security.py` | Vérifie que la requête SQL n’est pas dangereuse (exemple : empêche de supprimer des données). |
| `app.py` | C’est le cœur du projet. Il gère l’interface, l’affichage, les conversations, et orchestre tous les autres fichiers. |
| `history/` | Un dossier qui sauvegarde automatiquement toutes les conversations passées, pour qu’on puisse les retrouver plus tard. |
| `requirements.txt` | La liste de tous les outils Python nécessaires. Avec une seule commande, on peut tout installer. |

---

## 🧠 Comment l’IA comprend ta question ?

Pour que l’IA sache exactement ce qu’elle doit faire, on lui donne des **instructions très précises** (c’est ce qu’on appelle le **prompt système**). Ce prompt explique :

- Le nom de chaque table de la base (clients, produits, commandes...).
- Les colonnes de chaque table (exemple : la table `clients` contient `nom_client`, `pays_client`, `age_client`, etc.).
- Les règles à suivre (exemple : pour chercher un mot, il faut utiliser `ILIKE` pour ne pas tenir compte des majuscules/minuscules).
- Des exemples concrets de questions avec les requêtes SQL correspondantes.

**Pourquoi c’est important ?**  
Sans ces instructions, l’IA ne connaîtrait pas la structure de la base de données et pourrait inventer des colonnes qui n’existent pas, ce qui ferait planter l’application.

---

## 🛡️ La sécurité : comment on protège les données ?

Le chatbot peut générer des requêtes SQL, mais il ne doit surtout pas pouvoir supprimer ou modifier des données (ça pourrait être dangereux).

C’est le rôle du fichier `sql_security.py`. À chaque fois qu’une requête SQL est générée, ce fichier vérifie :

- Que la requête commence bien par `SELECT` (lecture seule) ou `WITH` (une autre façon d’écrire une requête).
- Qu’elle ne contient pas de mots interdits comme `DROP`, `DELETE`, `INSERT`, `UPDATE`, etc.

Si une requête n’est pas valide, elle est bloquée et l’utilisateur voit un message d’erreur.

---

## Les difficultés rencontrées (et comment on les a résolues)

### 1. Le fichier CSV était trop gros pour GitHub

Le fichier de données (plus de 100 Mo) a été refusé par GitHub, car la limite est de 100 Mo par fichier.

**Solution :** j'ai supprimé le fichier de l’historique Git pour qu’il soit complètement oublié, puis on a ajouté `*.csv` dans le fichier `.gitignore` pour qu’il ne soit plus jamais envoyé sur GitHub.

### 2. Les branche Git étaient en conflit

Après avoir réécrit l’historique, Git refusait de fusionner les branches `main` et `dev`.

**Solution :** J'ai d’abord synchronisé les branches, puis j'ai fusionné proprement pour unifier le code.

### 3. Les types de données dans PostgreSQL

L’IA générait des requêtes comme `SUM(montant_ventes)`, mais la colonne était enregistrée comme du texte, ce qui provoquait une erreur.

**Solution :** J'ai ajouté dans le prompt l’instruction de convertir les colonnes numériques avec `CAST(... AS NUMERIC)` ou `::NUMERIC`.

---

## Comment installer et lancer le projet ?

### Étape 1 – Récupérer le projet

```bash
git clone https://github.com/TCHAGANO/Chatbot_data_science.git
cd Chatbot_data_science

Étape 2 – Installer les outils
bash

pip install -r requirements.txt

Étape 3 – Créer la base de données dans PostgreSQL

    Ouvre pgAdmin.

    Faites un clic droit sur Databases → Create → Database.

    Nomme-la chatbot_db.

Étape 4 – Générer les données et les injecter
bash

python generate_chatbot_data.py # Génére  les données
python load_data.py  # les injectes dans les tables crées dans Postgree

Étape 5 – Lancer l’application
bash

streamlit run app.py

Votre navigateur s’ouvre automatiquement sur http://localhost:8501. Tu peux commencer à poser des questions 