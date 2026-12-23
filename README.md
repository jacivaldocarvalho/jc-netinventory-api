
# JC NetInventory API

REST API for network and telecommunications infrastructure inventory management.

## Overview

JC NetInventory API provides a centralized interface for managing network devices, designed for NOC operations, infrastructure automation, and network engineering.

## Technology Stack

- Python 3.12+
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Pydantic
- Docker Compose
- Pytest
- Ruff
- GitHub Actions

## Architecture

Modular monolith with separated API, service, repository, and persistence layers.

## Development Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

## Quality Gates

```bash
ruff check . && ruff format --check . && python -m pytest -v
```

## Project Status

Under active development.

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for more information.

## Author

**Jacivaldo Carvalho**

Telecommunications Engineer | DevOps Engineer | SRE | Networking

[GitHub](https://github.com/jacivaldocarvalho) | [LinkedIn](https://www.linkedin.com/in/jacivaldocarvalho) | [Website](https://www.jacivaldocarvalho.com/)

