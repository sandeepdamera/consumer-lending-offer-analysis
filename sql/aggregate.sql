-- The pilot has no randomized layout. Preserve all subsequent creative mailers
-- when measuring overlap, even if the letter did not display the rate.
CREATE VIEW creative AS
SELECT wave, risk, rate_shown, example_count, monthly_rate_pct,
       CASE
           WHEN long_deadline = 1 THEN 'long'
           WHEN medium_deadline = 1 THEN 'medium'
           WHEN short_extendible = 1 THEN 'short_extendible'
           ELSE 'short'
       END AS deadline,
       application, funded, adverse
FROM mailers
WHERE wave IN (2, 3);

-- Explicit zero-count rows reveal assignments that never occurred.
CREATE VIEW assignment_support AS
WITH risks AS (SELECT DISTINCT risk FROM creative),
     waves AS (SELECT DISTINCT wave FROM creative),
     display(rate_shown) AS (VALUES (0), (1)),
     layout(example_count) AS (VALUES (1), (4))
SELECT r.risk, w.wave, d.rate_shown, l.example_count,
       COUNT(c.example_count) AS mailed
FROM risks AS r
CROSS JOIN waves AS w
CROSS JOIN display AS d
CROSS JOIN layout AS l
LEFT JOIN creative AS c USING (risk, wave, rate_shown, example_count)
GROUP BY r.risk, w.wave, d.rate_shown, l.example_count;

-- One row per observed combination of the covariates used by the estimators.
CREATE VIEW rate_shown_cells AS
SELECT risk, wave, example_count, monthly_rate_pct, deadline,
       COUNT(*) AS mailed,
       SUM(application) AS applications,
       SUM(funded) AS funded_loans,
       SUM(adverse) AS collection_events
FROM creative
WHERE rate_shown = 1
GROUP BY risk, wave, example_count, monthly_rate_pct, deadline;
