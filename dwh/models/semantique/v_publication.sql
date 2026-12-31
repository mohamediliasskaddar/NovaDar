-- Sémantique : dernière publication des données (affichée sur les tableaux de bord, lot 5).
select max(publie_le) as publie_le, max(date_donnees) as date_donnees
from audit.publication
