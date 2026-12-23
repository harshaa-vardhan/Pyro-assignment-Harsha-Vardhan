-- SQL analysis
-- All queries are in sql/ota_report.sql (MySQL 8.0.16+). No MySQL server was available while writing this, so I ran the same logic on the sample data in SQLite as a cross-check; the results below match.
-- Question 8. Create the table and load the data
CREATE TABLE OTA_REPORT (
    TIMSI       CHAR(15)                   NOT NULL,
    MSG_SEQ     INT UNSIGNED               NOT NULL,
    CDT         DATETIME                   NOT NULL,
    MDT         DATETIME                   NULL,
    DLR_STATUS  ENUM('DELIVERED','FAILED') NOT NULL,
    PRIMARY KEY (TIMSI, MSG_SEQ),
    CONSTRAINT chk_mdt_after_cdt CHECK (MDT IS NULL OR MDT >= CDT)
);
-- 12 INSERT rows follow in the .sql file; the empty MDT of TIMSI ...008 is a real NULL.
TIMSI is CHAR, not a number, because it starts with zeros.
-- Question 9. Delivery time per TIMSI (first CDT to last MDT)
WITH per_timsi AS (
    SELECT TIMSI, MIN(CDT) AS first_cdt,
           MAX(CASE WHEN DLR_STATUS = 'DELIVERED' THEN MDT END) AS last_mdt
    FROM OTA_REPORT GROUP BY TIMSI
)
SELECT TIMSI, first_cdt, last_mdt,
       TIMESTAMPDIFF(SECOND, first_cdt, last_mdt)                AS delivery_seconds,
       ROUND(TIMESTAMPDIFF(SECOND, first_cdt, last_mdt) / 60, 2) AS delivery_minutes
FROM per_timsi ORDER BY TIMSI;
TIMSI	delivery_seconds	delivery_minutes
001010000000001	90	1.50
001010000000002	260	4.33
001010000000003	465	7.75
001010000000004	730	12.17
001010000000005	2010	33.50
001010000000006	6300	105.00
001010000000007	180	3.00
001010000000008	NULL	NULL
--Question 10. Slots with count, percentage and cumulative percentage
--The full query (slots CTE, LEFT JOIN so empty slots still appear, window functions for the percentages) is in the .sql file. Slots are half-open, [lo, hi) in seconds.
Slot	TIMSIs	%	Cumulative %
0-5 min	3	42.86	42.86
5-10 min	1	14.29	57.14
10-15 min	1	14.29	71.43
15-60 min	1	14.29	85.71
over 60 min	1	14.29	100.00
--Percentages are out of the 7 delivered TIMSIs, as the question says “each delivered TIMSI”. If the failed one were counted in the base (8 TIMSIs), the first row would be 37.5%.
--Question 11. TIMSIs never delivered
SELECT TIMSI, COUNT(*) AS messages_sent, MIN(CDT) AS first_cdt
FROM OTA_REPORT
GROUP BY TIMSI
HAVING SUM(DLR_STATUS = 'DELIVERED' AND MDT IS NOT NULL) = 0
ORDER BY TIMSI;
Result: 001010000000008 (one message, FAILED, no MDT).
-- Question 12. Why TIMESTAMPDIFF(SECOND, ...) and not MINUTE
-- TIMESTAMPDIFF returns only whole units and drops the remainder, so MINUTE turns 90 s into 1 and 299 s into 4. With SECOND nothing is lost, and dividing by 60 gives exact minutes (1.5). It also keeps the slot boundaries exact when a value sits right at 300 s, 600 s or 900 s.
