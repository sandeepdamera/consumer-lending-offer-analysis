-- Application tables (user data). Study tables are rebuilt separately.

CREATE TABLE IF NOT EXISTS saved_scenarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    offer_volume INTEGER NOT NULL,
    contribution_per_loan REAL NOT NULL,
    loss_per_collection REAL NOT NULL,
    rollout_cost REAL NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS study_strata (
    risk TEXT NOT NULL,
    wave INTEGER NOT NULL,
    example_count INTEGER NOT NULL,
    mailed INTEGER NOT NULL,
    applications INTEGER NOT NULL,
    funded_loans INTEGER NOT NULL,
    collection_events INTEGER NOT NULL,
    PRIMARY KEY (risk, wave, example_count)
);

CREATE INDEX IF NOT EXISTS idx_study_strata_risk_wave ON study_strata (risk, wave);