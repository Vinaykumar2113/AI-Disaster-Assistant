# Database

PostgreSQL in Docker, SQLite in development. The tables are defined in `backend/app/db.py`. All ids are UUIDs.

| Table | Columns |
| --- | --- |
| `users` | id, full_name, email (unique), password_hash, role, phone_number, created_at |
| `disaster_reports` | id, user_id, officer_id, disaster_type, description, latitude, longitude, severity, status, created_at |
| `shelters` | id, shelter_name, address, latitude, longitude, capacity, available_capacity |
| `alerts` | id, created_by, title, message, created_at |

Changes from the first design: officers are users with the `officer` role, so they have no table of their own, and alerts go to everyone, so they are stored once instead of once per user.
