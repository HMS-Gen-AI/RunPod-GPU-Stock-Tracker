# RunPod GPU Stock Tracker

A Python-based Terminal User Interface (TUI) application to track real-time GPU stock availability on RunPod. It provides live updates, historical trends, and "favorite" tracking, all within your terminal.

## Features

- **Live Dashboard**: Real-time table of GPU stock status (High, Medium, Low, None) and exact counts.
- **Interactive TUI**: Built with `textual` for mouse and keyboard support.
- **Favorites System**: customizable "Favorites" list. Toggle GPUs with `Space`.
- **Historical Charts**: ASCII-based line charts showing total stock vs. favorited stock trends over the last 24 hours.
- **Persistent Data**: Uses SQLite to store history and user preferences (favorites).

## Prerequisites

- Python 3.12+
- `uv` (Recommended for dependency management) or `pip`
- RunPod API Key

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd gpu-stock-runpod
   ```

2. **Set up Environment Variables:**
   Copy the example environment file and add your RunPod API key.
   ```bash
   cp .env.example .env
   ```
   Open `.env` and set your key:
   ```
   RUNPOD_API_KEY=rpa_xxxxxxxxxxxxxxxxxxxxxxxx
   ```

3. **Install Dependencies:**
   Using `uv` (recommended):
   ```bash
   uv sync
   ```
   Or using pip:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the application:

```bash
uv run main.py
```
(Or `python main.py` if using standard pip/venv)

### Controls

| Key | Action |
| :--- | :--- |
| `Space` | Toggle "Favorite" for the selected GPU |
| `R` | Force refresh data immediately |
| `Q` | Quit application |
| `↑` / `↓` | Navigate list |

## Project Structure

- `main.py`: Entry point.
- `src/app.py`: Main UI logic (Textual App & Widgets).
- `src/services/monitor.py`: Business logic for data collection and retrieval.
- `src/database.py`: SQLite interactions.
- `src/api.py`: RunPod GraphQL API client.
- `gpu_stock.db`: Local SQLite database (auto-created).

## Development

The project uses a clean separation of concerns:
- **MonitorService**: Handles data fetching (API) and storage (DB). It separates "collection" (write) from "view" (read) to ensure efficient updates.
- **GPUStockApp**: The UI layer that consumes `MonitorService`.

To reset all history data:
```bash
rm gpu_stock.db
```
