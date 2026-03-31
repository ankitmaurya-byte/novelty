-- ============================================
-- Novelty AI Project Assistant - Database Schema
-- Run this in Supabase SQL Editor
-- ============================================

-- Enable UUID generation
create extension if not exists "uuid-ossp";

-- ============================================
-- Projects
-- ============================================
create table projects (
    id uuid primary key default uuid_generate_v4(),
    name text not null,
    description text,
    status text not null default 'active' check (status in ('active', 'archived', 'completed')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- ============================================
-- Project Briefs
-- ============================================
create table project_briefs (
    id uuid primary key default uuid_generate_v4(),
    project_id uuid not null references projects(id) on delete cascade,
    title text not null,
    description text,
    goals text[],               -- array of goal strings
    target_audience text,
    reference_links text[],     -- array of URLs
    constraints text,           -- budget, timeline, tech constraints
    tags text[],
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique(project_id)          -- one brief per project
);

-- ============================================
-- Conversations
-- ============================================
create table conversations (
    id uuid primary key default uuid_generate_v4(),
    project_id uuid not null references projects(id) on delete cascade,
    title text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- ============================================
-- Messages
-- ============================================
create table messages (
    id uuid primary key default uuid_generate_v4(),
    conversation_id uuid not null references conversations(id) on delete cascade,
    role text not null check (role in ('user', 'assistant', 'system', 'tool')),
    content text not null,
    tool_use jsonb,             -- stores tool call details if role=assistant with tool_use
    tool_result jsonb,          -- stores tool result if role=tool
    created_at timestamptz not null default now()
);

-- ============================================
-- Images
-- ============================================
create table images (
    id uuid primary key default uuid_generate_v4(),
    project_id uuid not null references projects(id) on delete cascade,
    conversation_id uuid references conversations(id) on delete set null,
    prompt text not null,           -- generation prompt
    image_url text not null,        -- stored URL or base64 ref
    analysis text,                  -- Gemini analysis result
    metadata jsonb default '{}',
    created_at timestamptz not null default now()
);

-- ============================================
-- Project Memory (per-project knowledge store)
-- ============================================
create table project_memory (
    id uuid primary key default uuid_generate_v4(),
    project_id uuid not null references projects(id) on delete cascade,
    category text not null,         -- e.g. 'goal', 'decision', 'reference', 'insight', 'requirement'
    key text not null,              -- short identifier
    content text not null,          -- the actual memory content
    source text,                    -- where this came from (conversation, agent, user)
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique(project_id, category, key)
);

-- ============================================
-- Agent Jobs (background agent tracking)
-- ============================================
create table agent_jobs (
    id uuid primary key default uuid_generate_v4(),
    project_id uuid not null references projects(id) on delete cascade,
    job_type text not null default 'organize_memory',
    status text not null default 'pending' check (status in ('pending', 'running', 'completed', 'failed')),
    result jsonb,                   -- output/summary from the agent
    error text,                     -- error message if failed
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now()
);

-- ============================================
-- Indexes
-- ============================================
create index idx_briefs_project on project_briefs(project_id);
create index idx_conversations_project on conversations(project_id);
create index idx_messages_conversation on messages(conversation_id);
create index idx_messages_created on messages(created_at);
create index idx_images_project on images(project_id);
create index idx_memory_project on project_memory(project_id);
create index idx_memory_project_category on project_memory(project_id, category);
create index idx_agent_jobs_project on agent_jobs(project_id);
create index idx_agent_jobs_status on agent_jobs(status);

-- ============================================
-- Updated_at triggers
-- ============================================
create or replace function update_updated_at()
returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

create trigger trg_projects_updated before update on projects
    for each row execute function update_updated_at();

create trigger trg_briefs_updated before update on project_briefs
    for each row execute function update_updated_at();

create trigger trg_conversations_updated before update on conversations
    for each row execute function update_updated_at();

create trigger trg_memory_updated before update on project_memory
    for each row execute function update_updated_at();
