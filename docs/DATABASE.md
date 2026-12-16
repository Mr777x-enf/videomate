# PostgreSQL

Run backend/.venv/Scripts/python from the backend directory as .venv/Scripts/python -m alembic current. Use upgrade head to apply revisions. Revision 0e290b25b2fa creates three tables.

projects stores the UUID, brief, status, output reference and measured duration. scenes stores ordered narration, visual instructions, attribution and paths. rendering_jobs tracks stages, progress, completion counts, errors and timestamps. Both children reference projects.id with cascading deletes. Scene number is unique per project. A partial unique index limits running jobs to one per project. Mutating routes lock the parent row so concurrent edits cannot race a queued render.

Media paths are relative to storage and resolved under that directory. Back up both the PostgreSQL database and storage together.
