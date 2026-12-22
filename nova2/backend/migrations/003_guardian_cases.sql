-- Private account-scoped records for Guardian's user-submitted triage.
CREATE TABLE IF NOT EXISTS guardian_cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    submitted_text TEXT NOT NULL,
    submitted_domain VARCHAR(253),
    assessment_json TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_guardian_cases_user_created
    ON guardian_cases(user_id, created_at DESC);
