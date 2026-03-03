# Service Stations Telegram Bot

A Telegram bot for service station management with four user paths:

1. Check working hours of stations
2. Check order information
3. Book a repair
4. Request a call

## Features

- **User-friendly interface** with ReplyKeyboard main menu
- **FSM-based flows** for multi-step interactions
- **Redis storage** for FSM state persistence
- **PostgreSQL database** with asyncpg
- **Admin notifications** with InlineKeyboard actions
- **Station management** via CSV import
- **Docker containerization** for easy deployment

## Quick Start

### 1. Prerequisites

- Docker and Docker Compose
- Python 3.13+ (for local development)
- Telegram Bot Token from [@BotFather](https://t.me/botfather)

### 2. Setup

```bash
git clone <repository-url>
cd service_stations_bot

cp .env.example .env

# Configure .env and config.toml
nano .env

docker-compose up -d
```

### 3. Import Initial Data

```bash
# Prepare CSV files in data/ directory
# service_stations.csv and car_brands.csv (optional)

# Run migrations first
docker compose run --rm bot alembic upgrade head

# Import stations
docker compose run --rm bot python scripts/import_stations.py data/service_stations.csv

# Import car brands (optional)
docker compose run --rm bot python scripts/import_car_brands.py data/car_brands.csv
```

### 4. Bot Commands

- `/start` - Start the bot
- `/help` - Show help information
- `/cancel` - Cancel current operation

## Configuration

### Environment Variables

See `.env.example` for all available options.

### CSV File Formats

**stations.csv:**

```csv
name,address,phone,email,working_hours,notification_chat_id,is_active
"СТО Центр","ул. Ленина, 10","+79991234567","center@sto.ru","Пн-Пт: 9:00-18:00, Сб: 10:00-16:00","-1001234567890",true
```

**car_brands.csv** (optional):

```csv
brand_name
"Toyota"
"BMW"
"Mercedes-Benz"
```

## Development

### Local Setup

This project uses **uv** for dependency management.

```bash
# Install uv if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment and install dependencies
uv venv
source .venv/bin/activate
uv pip install -e .[dev]

# Run database migrations
uv run alembic upgrade head

# Run the bot
uv run main.py
```

### Testing

```bash
uv run pytest tests/
```

## Project Structure

```text
service_stations_bot/
├── config/                # Environment configuration
├── data/                  # CSV data files (stations, brands)
├── scripts/               # Utility scripts (CSV import, etc.)
├── migrations/            # Database migrations (Alembic)
├── service_stations_bot/  # Main application package
│   ├── bot/               # Telegram bot implementation
│   │   ├── handlers/      # Message and callback handlers
│   │   ├── keyboards/     # Reply and Inline keyboards
│   │   ├── middlewares/   # Bot middlewares
│   │   └── states/        # FSM state definitions
│   ├── database/          # Persistence layer
│   │   ├── connection.py  # Async engine and session setup
│   │   ├── models.py      # SQLAlchemy 2.0 Mapped models
│   │   └── repository.py  # Generic BaseRepository and CRUDs
│   ├── services/          # Business logic services
│   └── utils/             # Shared utility functions
├── tests/                 # Automated test suite
└── main.py                # Application entry point
```

## License

MIT License
