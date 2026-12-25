# AURA — AI-Powered Project Management & Business Intelligence

AURA (Artificial Unified Resource Analytics) is an organizational management and decision-support platform that brings employee operations, attendance, projects, tasks and business information into one application.

The project combines operational workflows with analytics and predictive-intelligence experiments to support management visibility.

## Core capabilities

- Employee, department and company management
- Attendance management and attendance-related analytics
- Project and task workflows
- Meetings and reporting
- Business-health dashboards
- AI-assisted analytics and report workflows
- Role-aware application navigation and access patterns

## Architecture

```text
Browser interface (HTML / CSS / Bootstrap)
                  |
             Flask routes
                  |
          Application services
                  |
             SQLite data
                  |
      Analytics / reporting modules
```

The application is built with a Python Flask backend and a server-rendered web interface. SQLite is used for local application data. Pandas, NumPy and scikit-learn are used in data and machine-learning workflows where applicable.

## Technology

| Area | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, Bootstrap, JavaScript |
| Database | SQLite |
| Data processing | Pandas, NumPy |
| Machine learning | scikit-learn and project-specific model integrations |
| Visualization | Chart.js |
| Mapping | Leaflet, OpenStreetMap |
| Reporting | PDF and spreadsheet generation |

## Local setup

**Prerequisites:** Python 3.12 or a compatible supported version, pip and a local SQLite environment.

1. Clone the repository.
2. Create and activate a virtual environment.
3. Install dependencies.
4. Configure the environment variables described below.
5. Initialize or provide a development database.
6. Start the Flask application.

```bash
git clone https://github.com/light337-hub/project-AURA.git
cd project-AURA
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS / Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

## Environment configuration

Use a local environment file or deployment environment variables. Never commit live credentials.

The security-hardening branch introduces these settings:

- `FLASK_SECRET_KEY` — a strong, random secret used to sign sessions
- `AURA_DATABASE` — optional database path; defaults to `database.db`
- `FLASK_COOKIE_SECURE` — set to `1` when running behind HTTPS
- `AURA_SMTP_APP_PASSWORD` — preferred SMTP credential source where supported

See the security-hardening pull request before deploying that branch. The default branch and the security branch do not yet have identical configuration requirements.

## Data and privacy

This repository has historically included local SQLite and employee-data files. Treat those as potentially sensitive. Do not use real employee or customer records in a public repository. Use synthetic demo data, restrict production data to private storage, and rotate any credential that may have been exposed.

A .gitignore rule does not remove files already tracked by Git or erase them from repository history. Existing tracked data and historical copies require a separate reviewed removal and history-cleanup procedure.

## Project status

AURA has a broad set of implemented management, reporting and dashboard modules. Predictive intelligence and assistant integrations have been developed iteratively. The exact availability of each feature depends on the checked-out branch and local configuration.

## Security review status

Security hardening is in progress in [pull request #1](https://github.com/light337-hub/project-AURA/pull/1). It proposes removal of a hardcoded Flask secret, password-hash migration at successful login, safer session defaults and safer credential handling.

The PR is still under review. Runtime testing, review of SMTP credential storage, tracked database/data cleanup and a complete Git-history scan remain necessary. Do not interpret the existence of the PR as a completed security audit.

## Maintainer

Prabhakar J  
[Portfolio](https://prabhakar-j-portfolio.vercel.app) · [GitHub](https://github.com/light337-hub) · [LinkedIn](https://www.linkedin.com/in/sk-prabhakar/)
