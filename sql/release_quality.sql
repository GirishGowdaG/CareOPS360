SELECT batch,count(*) AS hospital_days,sum(admissions) AS admissions FROM workspace.careops_dev_review01.gold GROUP BY batch ORDER BY batch;
SELECT reason,count(*) AS rejected FROM workspace.careops_dev_review01.quarantine GROUP BY reason;
SELECT snapshot,hospital FROM workspace.careops_dev_review01.forecasts GROUP BY snapshot,hospital HAVING count(*)<>7 OR count(DISTINCT target)<>7 OR min(selected)<0;
