# Saved plans

`save_plan(plan)` returns JSON text and `load_plan(text)` opens it. An opened plan behaves like the one that was saved, except that its undo history starts empty.

The finance dashboard reads our files too. It uses the keys `parents`, `revenue` and `goals`, so keep them as they are. Adding keys is fine.

Files from earlier versions must still open. They don't say who set which goal, so treat every goal in them as not set by a person.
