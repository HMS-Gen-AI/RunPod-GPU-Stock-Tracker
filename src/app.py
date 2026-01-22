from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, DataTable, Label, Static
from textual.binding import Binding
from textual import work
from rich.text import Text
from datetime import datetime
import asciichartpy

# Logic component
from src.services.monitor import MonitorService

class StockChart(Static):
    """A widget to display the stock history chart."""
    
    def update_chart(self, history_data):
        if not history_data:
            self.update("No history data yet...")
            return

        # history_data: list of (ts, total_count, fav_count)
        
        # Prepare series
        total_series = [row[1] if row[1] is not None else 0 for row in history_data]
        fav_series = [row[2] if row[2] is not None else 0 for row in history_data]
        
        # Limit to last 60 points
        limit = 60
        total_series = total_series[-limit:]
        fav_series = fav_series[-limit:]
        
        if not total_series:
            self.update("No data to plot")
            return
            
        # Plot with 2 series if we have favorite data
        config = {'height': 15, 'colors': [asciichartpy.blue, asciichartpy.yellow]}
        
        try:
            chart_str = asciichartpy.plot([total_series, fav_series], config)
            
            # Convert ANSI chart to Rich Text
            chart_text = Text.from_ansi(chart_str)
            
            # Add legend
            legend = Text.assemble(
                "\n",
                ("── Total Stock ", "blue"),
                (f"({total_series[-1]})", "default"),
                "  ",
                ("── Favorites ", "yellow"),
                (f"({fav_series[-1]})", "default")
            )
            
            self.update(chart_text + legend)
            
        except Exception as e:
            self.update(Text(f"Error drawing chart: {e}", style="red"))

class GPUStockApp(App):
    """The main TUI Application."""
    
    CSS = """
    Screen {
        layout: vertical;
    }
    
    DataTable {
        height: 1fr;
        border: solid green;
    }
    
    StockChart {
        height: 20;
        border: solid blue;
    }
    
    #status_bar {
        dock: top;
        height: 1;
        background: $accent;
        color: $text;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("space", "toggle_favorite", "Toggle Favorite"),
        Binding("r", "refresh", "Refresh Now"),
    ]
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("RunPod GPU Stock Tracker", id="status_bar")
        yield StockChart(id="chart")
        yield DataTable(cursor_type="row")
        yield Footer()
        
    def on_mount(self) -> None:
        self.title = "RunPod GPU Tracker"
        self.sub_title = "Press SPACE to toggle favorite"
        
        self.service = MonitorService()
        
        # Setup table columns
        table = self.query_one(DataTable)
        table.add_columns("Fav", "GPU Name", "Memory", "Count", "Status")
        
        # Initial load
        self.periodic_refresh()
        
        # Start timer for periodic updates
        self.set_interval(60, self.periodic_refresh)

    @work(exclusive=True, thread=True)
    def periodic_refresh(self):
        """
        Fetch data (save to DB) and update UI.
        This runs on a timer to ensure data is persisted periodically.
        """
        self.call_from_thread(self.query_one("#status_bar").update, f"Fetching data... {datetime.now().strftime('%H:%M:%S')}")
        try:
            self.service.collect_data()
            self.update_view()
        except Exception as e:
            self.call_from_thread(self.query_one("#status_bar").update, Text(f"Error: {e}", style="red"))

    @work(exclusive=True, thread=True)
    def update_view(self):
        """
        Get latest data from cache/DB and update UI (read-only).
        This is called by periodic_refresh and by user interactions (favorites).
        """
        try:
            gpu_data, history, favorites = self.service.get_dashboard_data()
            self.call_from_thread(self.update_ui, gpu_data, history, favorites)
        except Exception as e:
            self.call_from_thread(self.query_one("#status_bar").update, Text(f"Error: {e}", style="red"))

    def update_ui(self, gpu_data, history, favorites):
        # Update Chart
        self.query_one(StockChart).update_chart(history)
        
        # Update Table logic remains similar for now, could be moved to a custom Table widget if complex
        table = self.query_one(DataTable)
        
        # Store current cursor coordinate to restore it if possible
        cursor_coord = table.cursor_coordinate
        
        # Sort data
        sorted_data = sorted(gpu_data, key=lambda x: (x.get('id') not in favorites, -x.get('count', 0), x.get('displayName')))
        
        # Get current keys in table
        current_keys = set(table.rows.keys())
        new_keys = set()
        
        for gpu in sorted_data:
            gpu_id = gpu.get('id')
            new_keys.add(gpu_id)
            
            is_fav = gpu_id in favorites
            fav_mark = "★" if is_fav else " "
            fav_style = "bold yellow" if is_fav else ""
            
            name = gpu.get('displayName') or "Unknown"
            mem = f"{gpu.get('memory', '?')} GB"
            count = gpu.get('count') or 0
            status = gpu.get('stockStatus') or "Unknown"
            
            status_style = "green" if status == "High" else "yellow" if status == "Low" else "red"
            if count == 0:
                count_style = "dim"
            else:
                count_style = "bold green"
                
            # Content to render
            row_data = [
                Text(fav_mark, style="bold yellow"),
                Text(name, style=fav_style),
                mem,
                Text(str(count), style=count_style),
                Text(status, style=status_style)
            ]
            
            if gpu_id in current_keys:
                # Update row
                col_keys = [col.key for col in table.columns.values()]
                for col_idx, content in enumerate(row_data):
                    table.update_cell(gpu_id, col_keys[col_idx], content)
            else:
                # Add row
                table.add_row(*row_data, key=gpu_id)
        
        # Remove old rows
        for key in current_keys - new_keys:
            table.remove_row(key)
            
        # Update status bar
        total = sum(g.get('count', 0) for g in gpu_data)
        self.query_one("#status_bar").update(f"Updated: {datetime.now().strftime('%H:%M:%S')} | Total Available: {total}")

    def action_toggle_favorite(self):
        """Toggle favorite for selected row."""
        table = self.query_one(DataTable)
        try:
            row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
            gpu_id = row_key.value
            
            self.service.toggle_favorite(gpu_id)
            self.update_view()
            
        except Exception:
            pass

    def action_refresh(self):
        self.periodic_refresh()
