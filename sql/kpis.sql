-- Requêtes du tableau de bord (route GET /kpis)
-- Définitions :
--   devis en cours        = statut 'en attente'
--   taux de transformation = signés / (signés + perdus + en attente)  (les devis 'à refaire' et 'inconnu' sont exclus)

-- KPI 1 : nombre de devis en cours et leur montant
SELECT COUNT(*)                         AS devis_en_cours,
       COALESCE(SUM(montant_ht), 0)     AS montant_en_cours_ht
FROM devis
WHERE statut = 'en attente';

-- KPI 2 : taux de transformation (en %)
SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE statut = 'signé')
             / NULLIF(COUNT(*) FILTER (WHERE statut IN ('signé', 'perdu', 'en attente')), 0), 1)
       AS taux_transformation_pct
FROM devis;

-- KPI 3 : montant total signé
SELECT COUNT(*) AS devis_signes, COALESCE(SUM(montant_ht), 0) AS montant_signe_ht
FROM devis
WHERE statut = 'signé';

-- KPI 4 : CA signé par mois (date du devis)
SELECT TO_CHAR(date_trunc('month', date_devis), 'YYYY-MM') AS mois,
       COUNT(*)                                            AS devis_signes,
       SUM(montant_ht)                                     AS ca_signe_ht
FROM devis
WHERE statut = 'signé'
GROUP BY 1
ORDER BY 1;

-- KPI 5 : CA réellement facturé par mois (compta : ventes, compte 706000)
SELECT TO_CHAR(date_trunc('month', date_ecriture), 'YYYY-MM') AS mois,
       SUM(credit) - SUM(debit)                                AS ca_facture_ht
FROM ecriture_compta
WHERE journal = 'VE' AND compte = '706000'
GROUP BY 1
ORDER BY 1;
