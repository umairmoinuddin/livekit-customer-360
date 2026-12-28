-- Synthetic profile, shipment and service records. Age in minutes.
WITH profiles (tenant, customer_id, voice_ok, tier) AS (
    SELECT 'east','C1',1,'Plus'
    UNION ALL SELECT 'west','C1',1,'Basic'
    UNION ALL SELECT 'east','C2',0,'Plus'
),
shipments (tenant, customer_id, delivery, age_min) AS (
    SELECT 'east','C1','Arriving Friday',4
    UNION ALL SELECT 'west','C1','Delivered Tuesday',55
    UNION ALL SELECT 'east','C2','In transit',3
),
tickets (tenant,customer_id,case_status) AS (
    SELECT 'east','C1','Replacement review pending'
    UNION ALL SELECT 'west','C1','Resolved'
)
SELECT p.tenant,p.customer_id,p.voice_ok,p.tier,s.delivery,s.age_min,t.case_status
FROM profiles p LEFT JOIN shipments s ON p.tenant=s.tenant AND p.customer_id=s.customer_id
LEFT JOIN tickets t ON p.tenant=t.tenant AND p.customer_id=t.customer_id
ORDER BY p.tenant,p.customer_id;
