-- Sémantique : catalogue des fiches KPI (source unique, lot 1 §3). Chaque carte des
-- tableaux de bord renvoie à une ligne de cette vue.
select * from (values
  ('KPI-01','Taux de retour','Unités retournées (rattachées à la date de vente) ÷ unités vendues','< 5,5 % fin 2026','> 6,0 %','Directrice générale','Retardé','Clients'),
  ('KPI-02','NPS','(Σ promoteurs − Σ détracteurs) ÷ Σ réponses (9-10 / 0-6)','> 40 fin 2026','< 35 (Sud < 25)','Direction expérience client','Retardé','Clients'),
  ('KPI-03','Note moyenne des avis','Moyenne des notes converties /5 (note × 5 / échelle)','≥ 3,8','< 3,7 (petit électroménager)','Direction expérience client','Retardé','Clients'),
  ('KPI-04','Livraison à temps','Colis livrés au plus tard à la date promise ÷ colis livrés (mois de commande)','≥ 95 % (Sud ≥ 90 % contractuel)','< 90 %','Responsable logistique','Retardé','Processus internes'),
  ('KPI-05','Délai de résolution des tickets','Médiane (clôture − ouverture) en heures, tickets clos','≤ 36 h','> 40 h','Service client','Retardé','Processus internes'),
  ('KPI-06','Part des avis négatifs « panne » (4 sem. glissantes)','Avis négatifs pondérés du thème QUAL_PANNE ÷ avis négatifs pondérés, fenêtre 4 semaines','≤ 15 %','> 25 % ou +5 pts / 4 sem.','Chef de catégorie petit électroménager','Avancé','Processus internes'),
  ('KPI-07','Tickets pour 100 commandes','Tickets ouverts ÷ commandes × 100 (même mois)','≤ 8,5','> 9,0','Direction expérience client','Avancé','Processus internes'),
  ('KPI-08','Coût des remboursements','Montant remboursé ÷ unités vendues × 100 (DH)','≤ niveau 2024 (~6 900 DH/100 u.)','> 7 500 DH/100 u.','Directrice générale','Retardé','Financière')
) as t(code, nom, definition, cible, seuil_alerte, responsable, type_avance_retarde, perspective_bsc)
