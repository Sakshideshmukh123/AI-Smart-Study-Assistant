-- ExamPrep AI: practice quizzes saved through the FastAPI backend.
-- Replaced by "python -m alembic upgrade head", which creates all tables. See README.md.
-- A database made with this script is upgraded by that command and keeps its data.
-- Needed only when DATABASE_URL points to Supabase. Run it after schema.sql, in
-- the SQL Editor. It is safe to run again. Keep in step with
-- backend/app/models/quiz.py.

create table if not exists public.quizzes (
  id uuid primary key,
  owner_id uuid not null references auth.users(id) on delete cascade,
  mode varchar(20) not null check (mode in ('gemini', 'notes')),
  questions json not null,
  answers json,
  created_at timestamptz not null,
  submitted_at timestamptz
);

create index if not exists ix_quizzes_owner_id on public.quizzes (owner_id);

-- Only the backend may use this table. It holds the correct answers, so browsers
-- must not read it through Supabase's public API, even while signed in.
alter table public.quizzes enable row level security;
revoke all on table public.quizzes from anon, authenticated;
