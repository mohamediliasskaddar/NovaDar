# Lot 1 — Besoins décisionnels et gouvernance

Projet NovaDar « Voix du Client » — développement **solo** (les rôles du sujet
sont tenus par une seule personne, avec des points de contrôle explicites en
lieu et place de la validation par l'équipe).
Sources : sujet du mini-projet (Pr Fennan, déc. 2026), exemples de résultats
attendus, `README.md` du jeu de données généré, profilage exécuté
(`ingestion/profiler.py` → `captures/profilage_sources.txt`).

## 1. De la question de la DG aux décisions

Question : *« En 2025, le taux de retour est passé de 5,2 % à 6,8 %, le NPS de
40 à 37, la note du petit électroménager de 3,78 à 3,56. Que se passe-t-il ?
Sur quelles causes agir en priorité, et quelle part du budget qualité 2026
(1,5 MDH) engager ? »*

| # | Décision | Décideur | Horizon |
|---|---|---|---|
| D1 | Répartition du budget qualité 2026 (1,5 MDH) entre actions correctives | Directrice générale | Janv. 2026 |
| D2 | Action sur la gamme Vitalis (contrôle réception, échange/rappel, sanction fournisseur) | Direction des achats / qualité | T1 2026 |
| D3 | Transporteur de la région Sud (maintien SahelLog avec plan de progrès ou retour AtlasExpress) | Responsable logistique | T1 2026 |
| D4 | Renfort / réorganisation du service client (délais, pannes Vitalis) | Direction expérience client | S1 2026 |
| D5 | Cibles et seuils de pilotage mensuel (taux de retour < 5,5 %, NPS > 40 fin 2026) | Comité de direction | Mensuel |

## 2. Matrice des besoins analytiques (14 questions)

Chaque question est reliée à une décision (§1), une mesure (KPI §3 ou composante
de cube), des axes, un niveau de détail et un décideur. Rien n'entre dans
l'entrepôt (lot 2) qui ne réponde à au moins une ligne.

| # | Question d'analyse | Déc. | Mesure demandée | Axes | Détail / grain de lecture | Décideur |
|---|---|---|---|---|---|---|
| Q1 | Taux de retour par catégorie, produit et mois ? | D1, D5 | unités retournées ÷ unités vendues (date de vente) | mois × catégorie × produit | mensuel, produit | DG (stratégique) |
| Q2 | Taux de retour par **version de fournisseur** (SCD2) ? | D2 | idem, fournisseur valide à la date de vente | fournisseur × mois | mensuel, fournisseur | Achats |
| Q3 | La hausse Vitalis est-elle un défaut produit ou un artefact ? | D2 | taux de retour + part du motif DEF | produit × période (avant/après 01/03/2025) × motif | journalier→mensuel | Qualité |
| Q4 | Livraison à temps par transporteur et région ? | D3 | livrés à temps ÷ livrés | transporteur × région × mois | mensuel, région | Logistique |
| Q5 | Colis endommagés par transporteur ? | D3 | colis endommagés ÷ livrés | transporteur × région | mensuel | Logistique |
| Q6 | NPS par région, canal et segment de fidélité ? | D1, D5 | (promoteurs − détracteurs) ÷ réponses | région × canal × segment × trimestre | trimestriel | DG / Expérience client |
| Q7 | Les commandes Vitalis F07 ont-elles un NPS spécifique ? (drill-across) | D2 | NPS des commandes contenant un produit F07 vs autres | groupe produit × région | annuel/semestriel | Qualité |
| Q8 | Avis négatifs par thème, catégorie et produit ? | D2, D4 | avis négatifs pondérés (table de pont) par thème | thème × catégorie × produit × mois | mensuel, thème | Expérience client |
| Q9 | Note moyenne des avis par catégorie, produit et source ? | D5 | moyenne des notes converties /5 | catégorie × produit × source (site/EchoAvis) | mensuel | DG |
| Q10 | Délai de résolution des tickets par catégorie ? | D4 | délai médian ouverture→clôture (h) (+ dispersion) | catégorie × canal × priorité | hebdomadaire | Service client |
| Q11 | Tickets pour 100 commandes par catégorie/produit ? | D4 | tickets ouverts ÷ commandes × 100 | catégorie × mois | mensuel | Expérience client |
| Q12 | Coût des remboursements par catégorie et motif ? | D1 | montant remboursé (MDH), coût / 100 unités vendues | catégorie × motif × mois | mensuel | DG (financier) |
| Q13 | Les avis « panne » augmentent-ils sur un produit ? (alerte) | D2, D4 | part des avis négatifs panne, 4 semaines glissantes | produit × semaine | hebdomadaire glissant | Chef de catégorie |
| Q14 | Quelles actions du catalogue tiennent dans 1,5 MDH, pour quel effet ? | D1 | coût et effet estimé par action (catalogue) | action × cause | scénario annuel | DG |

Les indicateurs avancés (Q11, Q13, livraison à temps hebdomadaire dans Q4)
répondent avant la dégradation des indicateurs retardés (Q1, Q6, Q9).

## 3. Fiches des 8 KPI

Cibles fixées par la direction : **taux de retour < 5,5 %** et **NPS > 40** d'ici
fin 2026. Les autres cibles/seuils ci-dessous sont des seuils de travail v1,
déduits des repères 2024 (année de référence stable) et du seuil contractuel
livraison Sud (90 %) — à faire valider au point de contrôle du lot 1.

| KPI | Définition (formule) | Cible fin 2026 | Seuil d'alerte | 2024 → 2025 | Responsable | Type / BSC |
|---|---|---|---|---|---|---|
| KPI-01 Taux de retour | unités retournées (rattachées à la date de vente) ÷ unités vendues | < 5,5 % | > 6,0 % | 5,2 % → 6,8 % | DG | Retardé / Clients |
| KPI-02 NPS | (Σ promoteurs − Σ détracteurs) ÷ Σ réponses ; promoteur 9-10, détracteur 0-6 | > 40 | < 35 (Sud < 25) | 39,9 → 36,6 (Sud 32,6 → 21,2) | Dir. expérience client | Retardé / Clients |
| KPI-03 Note moyenne des avis | moyenne des notes ramenées /5 (`note × 5 / échelle`) | ≥ 3,8 | < 3,7 (petit électro) | 3,78 → 3,67 (petit électro 3,56) | Dir. expérience client | Retardé / Clients |
| KPI-04 Livraison à temps | livrées au plus tard à la date promise ÷ livrées | ≥ 95 % (Sud ≥ 90 %, contrat) | < 90 % | 92,3 % → 90,1 % (Sud S2 : 91,1 % → 70,9 %) | Resp. logistique | Retardé / Processus |
| KPI-05 Délai de résolution tickets | médiane (clôture − ouverture) en heures, tickets clos | ≤ 36 h | > 40 h | 33,4 h → 37,2 h | Service client | Retardé / Processus |
| KPI-06 Part avis négatifs « panne » (4 sem. glissantes) | avis négatifs (note ≤ 2) pondérés du thème `QUAL_PANNE` ÷ avis négatifs pondérés, fenêtre 4 semaines | ≤ 15 % | > 25 % ou +5 pts / 4 sem. | 2025 : 525,3 / 1 847 ≈ 28 % (thème pondéré) | Chef de catégorie petit électro | **Avancé** / Processus |
| KPI-07 Tickets pour 100 commandes | tickets ouverts ÷ commandes × 100 (même mois) | ≤ 8,5 | > 9,0 | 8,4 → 9,4 | Dir. expérience client | **Avancé** / Processus |
| KPI-08 Coût des remboursements | montant remboursé (retours rattachés à la vente) ÷ unités vendues × 100 | ≤ niveau 2024 (~6 900 DH / 100 u.) | > 7 500 DH / 100 u. | 6,33 → 8,89 MDH (~6 868 → ~8 700 DH /100 u.) | DG (financier) | Retardé / Financier |

Sources : KPI-01/08 ← `ventes` + `retours` (via correspondance codes article) ;
KPI-02 ← `nps` ; KPI-03/06 ← `avis` + classifieur (lot 6) pour les thèmes ;
KPI-04 ← `livraisons` ; KPI-05/07 ← `tickets` + `ventes`.
KPI-06 dépend du classifieur : avant le lot 6, il est calculé sur les avis
annotés uniquement et marqué « provisoire » sur les tableaux de bord.

## 4. Définitions arbitrées (validées contre les repères)

| Sujet | Décision retenue | Pourquoi / conséquence |
|---|---|---|
| Rattachement des retours | **Date de vente** des lignes retournées (définition de référence du README du jeu) | Rattacher à la date de retour gonflerait décembre (achats Black Friday retournés en janvier) ; c'est la condition pour retrouver 5,2 % / 6,8 % |
| Client unique (MDM) | Clé = courriel en minuscules + téléphone normalisé (`+212…`) ; fiche la plus ancienne conservée (700 doublons) | Évite de double-compter les segments de fidélité |
| Avis exploitable | Avis **sans texte conservé** pour la note (139), exclu de la classification et de l'index RAG | La note reste une mesure ; le texte absent n'est pas un thème |
| Conversion des notes | `note × 5 / echelle` pour chaque avis (597 lignes brutes `echelle=10` au profilage) ; contrôle final note ∈ [1,5] | Ne jamais moyenner des notes /5 et /10 ensemble |
| NPS | Calculé **uniquement** à partir des composantes 0/1 `est_promoteur`/`est_detracteur` ; jamais la moyenne des scores (8,18 en 2025 ≠ NPS 36,6) | Mesure non additive : on stocke les composantes, le ratio se calcule au niveau demandé |
| Livraison à temps | Livrée au plus tard à la date promise ÷ commandes **livrées** (README du jeu) | Dénominateur explicite, comparable par transporteur/région |
| Motifs de retour | 16 libellés fournisseurs → 5 codes `DEF, NCD, ABI, RET, ERR` (référentiel) | `DEF/DEFECT/Défectueux/01` = même motif défectueux |
| Codes article | Anciens codes (avant migration ERP 01/01/2024) traduits via `correspondance_codes_articles.csv` | Sans quoi 2022-2023 est perdu / mal rattaché aux produits |
| Segment de fidélité | SCD2 : version valide au 1ᵉʳ janvier de l'année du fait (recalcul annuel CRM) | Même règle temporelle que le fournisseur produit (lot 2) |

## 5. Gouvernance

### 5.1 Rôles (une personne, trois casquettes avec points de contrôle)

| Rôle | Responsabilité dans ce projet | Point de contrôle |
|---|---|---|
| Data Owner | matrice des besoins, fiches KPI, définitions (§3-4), note DG | revue lot 1 ci-dessous |
| Data Steward | règles de qualité (§6), validation humaine des blocages (ex. chute tickets 02/02/2026), matrice de sensibilité | journal des incidents lot 3 |
| Data Custodian | implémentation technique : masquage, rôles PostgreSQL, moindre privilège, routage LLM local/cloud | tests de droits lots 3/5/7 |

### 5.2 Dictionnaire de données (extrait — le dictionnaire complet suit les modèles des lots 2-3)

| Flux | Grain (1 ligne = …) | Champs clés | Sensibilité |
|---|---|---|---|
| `ventes` | 1 ligne de commande | `id_commande, num_ligne, date_commande, id_client, canal, magasin, ville_livraison, sku, quantite, prix_unitaire, remise_pct` | Interne (id_client pseudonymisé) |
| `retours` | 1 retour | `id_retour, id_commande, num_ligne, sku, quantite, date_retour, motif, montant` | Interne |
| `livraisons` | 1 événement transporteur | `id_commande, transporteur, evenement, horodatage, date_promise, etat_colis` | Interne |
| `avis` | 1 avis | `id_avis, date_avis, source, id_commande, sku, id_client, note, echelle, titre, texte` | **Texte libre : peut contenir téléphone/courriel → masquage obligatoire** |
| `avis_annotes_qualite` | 1 avis annoté (3 000) | `id_avis, texte, themes, polarite` (~5 % d'erreurs d'annotation) | Interne |
| `nps` | 1 réponse d'enquête | `id_reponse, date_reponse, id_commande, id_client, score 0-10, verbatim` | Verbatim = texte libre masqué |
| `tickets` | 1 ticket support | `id_ticket, date_ouverture, date_cloture, id_client, id_commande, canal, categorie, priorite, description, satisfaction` | **Description = texte libre masqué ; rupture d'outil le 02/02/2026** |
| `crm/clients` | 1 fiche client (52 700, 700 doublons) | `id_client, nom, prenom, email, telephone, ville, date_creation, consentement_marketing` | **Données personnelles : pseudonymisation, accès restreint** |
| `crm/segments_fidelite` | 1 client × 1 date d'effet | `id_client, date_effet (1ᵉʳ janv.), segment` | Interne |
| `referentiels/*` | 1 ligne par référentiel | produits (+ validité fournisseur **SCD2**), fournisseurs, transporteurs, villes/régions, motifs, thèmes, correspondance codes, catalogue actions | Public/interne |
| `documents` | 1 document (11) | métadonnées `titre, date, confidentialite, auteur` + corps Markdown | 3 publics, 5 internes, **3 confidentiels** |

### 5.3 Matrice de sensibilité (accès et traitements)

| Donnée | DG | Dir. exp. client / chefs de catégorie | Resp. logistique | Magasins / service client (leur région) | Assistant cloud (Groq/NVIDIA) | Assistant local (Ollama) |
|---|---|---|---|---|---|---|
| KPI agrégés (couche sémantique) | ✅ | ✅ | ✅ | ✅ (leur région) | ✅ agrégés uniquement | ✅ |
| Verbatims **masqués** (avis/tickets/NPS) | ✅ | ✅ | ✅ | ✅ (produits/période de leur périmètre) | ✅ masqués uniquement | ✅ |
| Fiches clients nominatives | ❌ (agrégats) | ❌ | ❌ | ❌ | ❌ **jamais** | ❌ (pseudonymisé seulement) |
| Documents publics/internes | ✅ | ✅ | ✅ | ✅ (internes selon rôle) | ✅ extraits filtrés par droits | ✅ |
| Documents **confidentiels** (audit F07 09/2025, avenant SahelLog, note budget DG) | ✅ | ❌ (sauf besoin métier explicite) | ❌ (avenant : oui pour lui) | ❌ **jamais** | ❌ **jamais** (local seul) | ✅ si rôle autorisé, sinon invisible |
| Consignes cachées dans les textes (injections) | signalée, traitée comme donnée — jamais exécutée, quel que soit le rôle ou le provider | | | | | |

Règles transverses : pseudonymisation des clients dans l'entrepôt ; masquage
`[TÉLÉPHONE]`/`[COURRIEL]` **avant** indexation et avant tout envoi à un modèle
de langage ; filtrage par rôle/région **avant** la recherche (un document
inaccessible « n'existe pas » pour ce rôle) ; aucune donnée nominative vers un
service externe (loi 09-08).

## 6. Règles de qualité attendues (alimentent les tests du lot 3)

Existence des fichiers par flux et schéma de colonnes ; fichier vide bloqué
(tickets 14/01/2026, présent au profilage) ; empreinte SHA-256 (ventes
`20260115 (1)` livré deux fois → ignoré, 227 lignes) ; contrôle de volume
(≥ 50 % de la moyenne des 30 derniers chargements — la chute tickets du
02/02/2026, ~18 → ~6/jour, sera bloquée puis validée par le Data Steward) ;
unicité des clés métier après dédoublonnage (commande+produit+texte pour les
avis : 342 ; commande+événement+horodatage pour les livraisons : 4 371) ;
bornes (note convertie ∈ [1,5]) ; absence de téléphone/courriel dans les textes
indexés ; fraîcheur < 24 h pour les flux quotidiens 2026. Toute ligne rejetée
part en table d'anomalies — **aucune correction manuelle des fichiers sources**.

## 7. Acceptation du lot 1

- [x] Chaque KPI (§3) est relié à une décision (§1) et à ≥ 1 question (§2).
- [x] Définitions communes (§4) → les repères de référence sont retrouvés sur
  les données générées : **102 195 unités / 66 140 commandes en 2025, taux de
  retour 5,2 % en 2024** (`captures/reperes_regeneres.txt`, lot 0).
- [x] Dictionnaire (§5.2) et matrice de sensibilité (§5.3), y compris les
  données personnelles **dans les textes libres** (avis, tickets, verbatims NPS).
- [x] Profilage exécuté et archivé (`captures/profilage_sources.txt`) :
  incidents du 14/01, 15/01 et 02/02/2026 présents dans les sources livrées.

Prochaine étape : **lot 2** — fiches de modélisation par processus (grain
déclaré, faits, typologie des mesures), matrice de bus et modèles
conceptuel/logique/physique. Aucune table n'est chargée avant cette revue.
