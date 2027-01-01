-- VocaSales data model (docs/pa2/D_architecture.md, Figure D5).
-- Rules that must never be broken are database constraints, not only application checks.

CREATE TABLE teams (
    team_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name     text NOT NULL UNIQUE
);

CREATE TABLE users (
    user_id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    team_id        bigint NOT NULL REFERENCES teams,
    email          text NOT NULL UNIQUE,
    full_name      text NOT NULL,
    password_hash  text NOT NULL,
    role           text NOT NULL CHECK (role IN ('representative', 'manager', 'analyst', 'administrator')),
    is_demo        boolean NOT NULL DEFAULT false
);

-- Only a hash of the session token is stored, so a database leak does not expose live sessions.
CREATE TABLE sessions (
    token_hash  text PRIMARY KEY,
    user_id     bigint NOT NULL REFERENCES users ON DELETE CASCADE,
    expires_at  timestamptz NOT NULL
);

CREATE TABLE deals (
    deal_id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    team_id            bigint NOT NULL REFERENCES teams,
    source_key         text NOT NULL,
    representative_id  bigint NOT NULL REFERENCES users,
    outcome            text NOT NULL CHECK (outcome IN ('won', 'lost', 'open')),
    amount             numeric(14, 2) NOT NULL CHECK (amount >= 0),
    currency           char(3) NOT NULL,
    close_date         date NOT NULL,
    updated_at         timestamptz NOT NULL DEFAULT now(),
    UNIQUE (team_id, source_key)                       -- FR-4: a repeated import cannot duplicate a deal
);

CREATE TABLE calls (
    call_id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    deal_id         bigint NOT NULL REFERENCES deals,  -- FR-5: exactly one deal
    recording_id    text NOT NULL,
    audio_key       text,
    language        text NOT NULL CHECK (language IN ('ru', 'kk', 'mixed')),
    consent_ref     text NOT NULL CHECK (consent_ref <> ''),  -- NFR-8: no consent, no call
    is_synthetic    boolean NOT NULL DEFAULT false,
    recorded_at     timestamptz NOT NULL,
    duration_s      double precision NOT NULL CHECK (duration_s > 0),
    waveform        jsonb,
    transcript_check text NOT NULL DEFAULT 'not_needed'
                    CHECK (transcript_check IN ('not_needed', 'required', 'done')),
    uploaded_by     bigint NOT NULL REFERENCES users,
    created_at      timestamptz NOT NULL DEFAULT now(),
    deleted_at      timestamptz,
    UNIQUE (deal_id, recording_id)
);

-- ADR-002: the job table is the queue.
CREATE TABLE jobs (
    job_id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    call_id       uuid NOT NULL REFERENCES calls,
    kind          text NOT NULL DEFAULT 'transcribe' CHECK (kind IN ('transcribe', 'extract', 'delete')),
    status        text NOT NULL DEFAULT 'queued'
                  CHECK (status IN ('queued', 'processing', 'completed', 'failed')),
    attempts      int NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 3),  -- FR-7: never a fourth run
    progress      real NOT NULL DEFAULT 0,
    error         text,
    lease_id      uuid,
    lease_until   timestamptz,
    available_at  timestamptz NOT NULL DEFAULT now(),
    created_at    timestamptz NOT NULL DEFAULT now(),
    started_at    timestamptz,
    finished_at   timestamptz
);
CREATE INDEX jobs_open ON jobs (created_at) WHERE status IN ('queued', 'processing');
CREATE INDEX jobs_by_call ON jobs (call_id, created_at DESC);

CREATE TABLE workers (
    worker_id   text PRIMARY KEY,
    model_name  text NOT NULL,
    last_seen   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE transcripts (
    transcript_id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    call_id               uuid NOT NULL REFERENCES calls,
    version               int NOT NULL CHECK (version >= 1),
    language              text NOT NULL,
    language_probability  real,
    model_name            text NOT NULL,
    processing_s          double precision NOT NULL,
    created_by            bigint REFERENCES users,      -- NULL: written by the Speech Worker
    created_at            timestamptz NOT NULL DEFAULT now(),
    UNIQUE (call_id, version)
);

CREATE TABLE segments (
    segment_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transcript_id  bigint NOT NULL REFERENCES transcripts ON DELETE CASCADE,
    idx            int NOT NULL,
    start_s        double precision NOT NULL CHECK (start_s >= 0),
    end_s          double precision NOT NULL,
    text           text NOT NULL,
    edited         boolean NOT NULL DEFAULT false,
    CHECK (start_s < end_s),                            -- FR-8
    UNIQUE (transcript_id, idx)
);

CREATE TABLE findings (
    finding_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transcript_id  bigint NOT NULL REFERENCES transcripts ON DELETE CASCADE,
    type           text NOT NULL CHECK (type IN ('objection', 'action')),
    category       text NOT NULL,
    due_text       text,
    due_date       date,
    responsible    text CHECK (responsible IN ('seller', 'customer')),
    status         text NOT NULL DEFAULT 'draft'
                   CHECK (status IN ('draft', 'confirmed', 'corrected', 'rejected')),  -- FR-13
    needs_recheck  boolean NOT NULL DEFAULT false,      -- FR-10: its evidence was edited
    revision       int NOT NULL DEFAULT 1,
    created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX findings_by_transcript ON findings (transcript_id);

-- A finding is "supported" when it has at least one evidence row (ADR-003).
CREATE TABLE evidence (
    evidence_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    finding_id   bigint NOT NULL REFERENCES findings ON DELETE CASCADE,
    segment_id   bigint NOT NULL REFERENCES segments ON DELETE CASCADE,
    quote        text NOT NULL,
    overlap      real NOT NULL,
    UNIQUE (finding_id, segment_id)
);
CREATE INDEX evidence_by_segment ON evidence (segment_id);

CREATE TABLE review_events (
    event_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    finding_id  bigint NOT NULL REFERENCES findings ON DELETE CASCADE,
    actor_id    bigint NOT NULL REFERENCES users,
    action      text NOT NULL,
    old_value   jsonb NOT NULL,
    new_value   jsonb NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX review_events_by_finding ON review_events (finding_id);

-- Content-free log of imports and deletions (FR-4, FR-18).
CREATE TABLE audit_log (
    audit_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    team_id     bigint NOT NULL REFERENCES teams,
    actor_id    bigint REFERENCES users,
    action      text NOT NULL,
    entity      text NOT NULL,
    entity_id   text NOT NULL,
    details     jsonb NOT NULL DEFAULT '{}',
    created_at  timestamptz NOT NULL DEFAULT now()
);
