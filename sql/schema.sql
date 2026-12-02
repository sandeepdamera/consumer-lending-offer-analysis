CREATE TABLE mailers (
    wave INTEGER NOT NULL,
    risk TEXT NOT NULL,
    rate_shown INTEGER,
    example_count INTEGER,
    monthly_rate_pct REAL,
    long_deadline INTEGER,
    medium_deadline INTEGER,
    short_extendible INTEGER,
    application INTEGER NOT NULL,
    funded INTEGER NOT NULL,
    adverse INTEGER NOT NULL
);
