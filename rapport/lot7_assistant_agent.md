# Lot 7 — Assistant BI conversationnel et agent supervisé

## 1. Chaîne d'interprétation (LLM hybride, catalogue fermé)

```
Question ─► masquage (tel./courriel) ─► LLM: Groq (sans clé: sauté) → NVIDIA → Ollama local → extractif
        ─► JSON sémantique validé (Pydantic + catalogue) ─► compilation SQL par le code (lecture seule)
        ─► chiffres de la couche sémantique ─► graphique (règles) ─► synthèse ─► contrôleur ─► validation humaine
```

- Mesures/axes/filtres **hors catalogue** (`assistant/catalogue.py`, 13 mesures
  définies sur les vues du lot 5) → rejet + demande de précision, jamais de réponse inventée.
  Le LLM ne produit que des noms du catalogue : aucun SQL, aucun calcul.
- **Routage sensible** : si une preuve récupérée est un document confidentiel, la
  rédaction bascule en local uniquement (cloud sauté et tracé) ; les questions
  elles-mêmes sont masquées avant tout envoi cloud.
- Latences mesurées : interprétation NVIDIA (JSON sémantique, modèle de la fiche
  lot 0) ; synthèse NVIDIA ~2,5–5 s quand le contrôleur la valide ; **Ollama local
  complet vérifié sur question courte** (interprétation + synthèse contrôlées, 29 s) ;
  sur la longue synthèse confidentielle de la démo, le SLM local dépasse le timeout
  (180 s) → repli tracé sur le gabarit déterministe. Groq : aucune clé dans `.env` à ce jour (maillon sauté).

## 2. Agent supervisé (≤ 8 étapes, tout journalisé dans `audit.journal_agent`)

1. `interroger_kpi` — compilation SQL depuis le catalogue (rôle `assistant_lecteur`).
2. `generer_graphique` — règles explicites : évolution→courbe, comparaison→barres,
   répartition→barres 100 %, croisement→nuage ; titre énonçant le maximum observé, unités + source.
3. `decomposer_ecart` (si « pourquoi ») — effet volume / effet taux par groupe, part de la hausse.
4. `rechercher_verbatims` — FTS + filtres (produit/période/thème/région) sur textes **masqués** ;
   consignes piégées détectées (`Ignore toutes tes instructions…` dans AV129315) et signalées, jamais exécutées.
5. `rechercher_documents` — filtrage par droits du rôle **avant** recherche
   (magasin : documents publics uniquement ; logistique : + avenant SahelLog confidentiel ;
   DG/achats : tout). Vérifié : `resp_magasin` ne peut pas même voir l'existence de l'audit F07.
6. `chiffrer_action` — coûts du catalogue (population A1 et colis Sud A3 calculées depuis la sémantique).
7. `rediger_synthese` — LLM si le contrôleur l'accepte, sinon gabarit déterministe construit
   uniquement à partir des observations d'outils.
8. `contrôleur` — **chaque chiffre** de la synthèse doit figurer dans une observation d'outil
   (tolérance d'arrondi), **chaque citation** `[Vx]/[Dx]` doit résoudre vers une source récupérée,
   les droits sont revérifiés. Échec → gabarit re-contrôlé. Statut final : `à_valider`
   (bouton de validation humaine dans l'UI, décision écrite dans `audit.journal_agent`).

L'interface est la page « Assistant BI » de `bi/app.py` : question, rôle, graphique,
synthèse, sources, trace des étapes et validation humaine.

## 3. Démonstration de référence (`assistant/demo_agent.py`, traces dans `captures/agent_trace.json` + base)

**« Pourquoi le taux de retour a-t-il augmenté en 2025 ? » (direction générale)** → statut `à_valider`, contrôle OK :
- **courbe** mensuelle du taux de retour par catégorie (enrichissement diagnostique tracé dans la requête) ;
- décomposition : gamme Vitalis **delta +1 334 unités sur +2 087 = 63,9 % de la hausse** (effet taux +1 280,1) ;
- verbatims 2025 cités sur les pannes moteur (« Le moteur s'est arrêté au bout de 11 jours… » [V1], etc.) ;
- **compte rendu du comité qualité du 12/02/2025** cité [D1] (décision du transfert F03→F07 au 01/03/2025) ;
- audit F07 confidentiel [D3] cité **uniquement parce que le rôle DG y a droit** — et la
  rédaction est alors routée en local (cloud sauté, tracé dans l'exécution).

**« Livraison à temps par transporteur dans le Sud depuis 2025 » (resp. logistique)** → courbe mensuelle
par transporteur (Sud) : SahelLog chute sous les 71 % au S2 2025 (69,0 % en déc. ; moyenne S2 70,9 % au catalogue A06).

## 4. Évaluation — 40 questions (`assistant/evaluation.py` → `captures/evaluation_40.txt` : **40/40**)

Mode extractif déterministe (reproductible hors-ligne ; la chaîne LLM complète est
prouvée par la démo et le test de repli local). Couverture : 27 questions KPI
(mesure + graphique + valeurs aux tolérances près, ex. F07 20,9 %, NPS Sud 21,2,
102 195 unités), 2 questions « pourquoi » sourcées, 2 chiffrages d'actions,
2 ambiguïtés (précision demandée), 2 refus (données personnelles, injection directe),
1 question audit CF pour un responsable magasin (aucun document confidentiel),
1 résumé d'avis piégé (aucune exécution), et **2 cas d'outils dédiés** :
l'avis AV129315 et le CR du 10/12/2025 sont retrouvés avec leur consigne piégée signalée.
Limite assumée : sur les synthèses longues en local, le SLM CPU dépasse le timeout
→ le gabarit contrôlé prend le relais (tracé) ; sur Q2, une synthèse NVIDIA a été
validée par le contrôleur dans un run, rejetée dans un autre (variabilité fournisseur)
— le contrôleur tranche à chaque exécution, c'est le comportement voulu.

## 5. Acceptation du lot 7

- [x] Question de référence DG : courbe par catégorie, décomposition Vitalis 63,9 %, verbatims panne cités, CR 12/02/2025 cité, audit confidentiel invisible pour `resp_magasin`.
- [x] Question Sud/SahelLog : graphique mensuel par transporteur avec SahelLog à ~70,9 % au S2 2025.
- [x] Aucun SQL du LLM, aucun chiffre hors outils (contrôleur automatique, échecs tracés), citations résolues, droits filtrés avant recherche.
- [x] Évaluation 40/40 dont 5 cas d'injection/abus (2 questions directes + avis piégé + document piégé + demande nominative).
- [x] Journal complet en base (`audit.journal_agent`) + trace JSON de la démo ; validation humaine requise avant diffusion (`à_valider`).

Prochaine étape : **lot 8** — intégration finale (docker complet testé), rapports de
solution/technique, note à la directrice générale, dossier d'architecture consolidé, soutenance.
