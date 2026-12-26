#!/bin/sh
# Runs once, when the database volume is first created.
set -e
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -v core="$CORE_DB_PASSWORD" -v mkt="$MARKETING_DB_PASSWORD" <<'SQL'
CREATE ROLE sang_core LOGIN PASSWORD :'core';
CREATE ROLE sang_marketing LOGIN PASSWORD :'mkt';
CREATE DATABASE sang OWNER sang_core;
CREATE DATABASE sang_test OWNER sang_core;
SQL
