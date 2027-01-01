-- ExamPrep AI: documents saved through the FastAPI backend.
-- Replaced by "python -m alembic upgrade head", which creates all tables. See README.md.
-- A database made with this script is upgraded by that command and keeps its data.
-- Needed only when DATABASE_URL points to Supabase. Run it after schema.sql, in
-- the SQL Editor. It is safe to run again. Keep in step with
-- backend/app/models/document.py.

create table if not exists public.documents (
  id uuid primary key,
  owner_id uuid not null references auth.users(id) on delete cascade,
  category varchar(20) not null check (category in ('syllabus', 'pyq', 'notes')),
  filename varchar(255) not null,
  pages integer not null,
  text text not null,
  created_at timestamptz not null
);

create index if not exists ix_documents_owner_id on public.documents (owner_id);

-- Only the backend may use this table. With RLS on and no policies, browsers
-- cannot read it through Supabase's public API, even while signed in.
alter table public.documents enable row level security;
revoke all on table public.documents from anon, authenticated;
