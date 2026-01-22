from src.database import init_db, save_stock, get_history, toggle_favorite, get_favorites
from src.api import fetch_gpu_stock

class MonitorService:
    """Service to handle GPU stock monitoring logic."""
    
    def __init__(self):
        init_db()
        self._last_gpu_data = []

    def collect_data(self):
        """
        Fetch data from API, save to DB, and cache it.
        Run this periodically (e.g., every 60s).
        """
        # 1. Fetch
        gpu_data = fetch_gpu_stock()
        
        if gpu_data:
            # 2. Save
            save_stock(gpu_data)
            # 3. Cache
            self._last_gpu_data = gpu_data

    def get_dashboard_data(self):
        """
        Get current cached data and history from DB.
        Run this whenever UI needs updates (timer or interaction).
        
        Returns:
            tuple: (List[dict], List[tuple], Set[str])
                - gpu_data: List of current GPU stock details
                - history: List of historical data points (ts, total, fav)
                - favorites: Set of favorite GPU IDs
        """
        # Data might be empty initially if collect_data hasn't run yet
        if not self._last_gpu_data:
             # Just return empty list if cache is empty
             pass

        # Get history (aggregated)
        history = get_history(hours=24)
        
        # Get favorites
        favorites = get_favorites()
        
        return self._last_gpu_data, history, favorites

    def toggle_favorite(self, gpu_id):
        """
        Toggle favorite status for a GPU.
        
        Args:
            gpu_id (str): The ID of the GPU to toggle.
        """
        toggle_favorite(gpu_id)

    def get_favorites(self):
        """
        Get current favorites.
        
        Returns:
            set: A set of favorite GPU IDs.
        """
        return get_favorites()
