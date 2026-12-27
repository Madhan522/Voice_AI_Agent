CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY, name TEXT NOT NULL, location TEXT NOT NULL,
    language TEXT NOT NULL, do_not_call INTEGER NOT NULL DEFAULT 0 CHECK (do_not_call IN (0,1))
);
CREATE TABLE IF NOT EXISTS technicians (
    technician_id TEXT PRIMARY KEY, name TEXT NOT NULL, specialization TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS technician_slots (
    slot_id TEXT PRIMARY KEY, technician_id TEXT NOT NULL REFERENCES technicians(technician_id),
    visit_date TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL,
    UNIQUE(technician_id, visit_date, start_time),
    CHECK(start_time < end_time)
);
CREATE TABLE IF NOT EXISTS visits (
    visit_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    appliance TEXT NOT NULL, visit_date TEXT NOT NULL,
    slot_id TEXT UNIQUE REFERENCES technician_slots(slot_id),
    status TEXT NOT NULL, problem TEXT, landmark TEXT, reason TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS waiting_list (
    waiting_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(customer_id),
    appliance TEXT NOT NULL, visit_date TEXT NOT NULL, preference TEXT NOT NULL,
    priority INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'WAITING'
);
CREATE TABLE IF NOT EXISTS call_responses (
    response_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, visit_id TEXT NOT NULL REFERENCES visits(visit_id),
    stage TEXT NOT NULL, response TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_visits_date ON visits(visit_date);
CREATE INDEX IF NOT EXISTS idx_calls_run ON call_responses(run_id);
CREATE TABLE IF NOT EXISTS final_schedule (
    visit_id TEXT PRIMARY KEY REFERENCES visits(visit_id),
    slot_id TEXT NOT NULL UNIQUE REFERENCES technician_slots(slot_id),
    reason TEXT NOT NULL
);
