# API

Every path starts with `/api`. Interactive docs are at `/docs` when the server is running.

| Method | Path | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/register`, `/login` | Anyone | Get an access token |
| GET | `/profile` | Logged in | Your account |
| POST | `/reports` | Logged in | Report a disaster |
| GET | `/reports` | Logged in | Your reports; all reports for officers and admins |
| GET | `/reports/{id}` | Owner, officer, admin | One report |
| PUT | `/reports/{id}/status` | Officer, admin | Move to the next step |
| PUT | `/reports/{id}/photo` | Owner | Add or replace the photo |
| GET | `/reports/{id}/photo` | Owner, officer, admin | See the photo |
| DELETE | `/reports/{id}` | Owner before it is accepted, admin | Delete a report |
| GET | `/shelters` | Anyone | All shelters |
| GET | `/shelters/nearby?latitude=&longitude=` | Anyone | Closest shelters with space |
| POST | `/shelters` | Admin | Add a shelter |
| PUT | `/shelters/{id}` | Officer, admin | Update a shelter |
| DELETE | `/shelters/{id}` | Admin | Remove a shelter |
| GET | `/notifications` | Anyone | Latest 50 alerts |
| POST | `/notifications` | Officer, admin | Send an alert |
| POST | `/ai/chat` | Logged in | Ask the safety assistant |
| GET | `/analytics` | Officer, admin | Report counts and free shelter places |
| GET | `/users` | Admin | List users |
| PUT | `/users/{id}` | Admin | Change a user's role |
