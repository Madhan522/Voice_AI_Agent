// Run in mongosh after executing a live-mode scenario:
// use voice_ai
db.call_logs.findOne();
db.call_logs.find({human_handoff: true}, {run_id:1, visit_id:1, status:1, reason:1, details:1});
