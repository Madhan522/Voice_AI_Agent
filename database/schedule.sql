-- PostgreSQL: run for tomorrow in pgAdmin (India date).
SELECT t.name AS technician, s.visit_date, s.start_time, s.end_time,
       c.name AS customer, v.appliance, v.status, f.reason
FROM final_schedule f JOIN visits v ON f.visit_id=v.visit_id
JOIN technician_slots s ON f.slot_id=s.slot_id
JOIN technicians t ON t.technician_id=s.technician_id
JOIN customers c ON c.customer_id=v.customer_id
WHERE s.visit_date=(CURRENT_DATE + 1)::text
ORDER BY t.technician_id, s.start_time;
