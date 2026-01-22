import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

RUNPOD_API_KEY = os.getenv("RUNPOD_API_KEY")
GRAPHQL_URL = f"https://api.runpod.io/graphql?api_key={RUNPOD_API_KEY}"

def fetch_gpu_stock():
    """
    Fetch GPU stock information from RunPod GraphQL API.
    Returns a list of dictionaries with GPU details.
    """
    if not RUNPOD_API_KEY:
        raise ValueError("RUNPOD_API_KEY not found in environment variables.")

    query = """
    query AllGpuStock {
      gpuTypes {
        id
        displayName
        memoryInGb
        secureCloud
        communityCloud
        lowestPrice(input: { gpuCount: 1, secureCloud: true }) {
          stockStatus
          maxUnreservedGpuCount
        }
      }
    }
    """
    
    try:
        response = requests.post(GRAPHQL_URL, json={'query': query})
        response.raise_for_status()
        data = response.json()
        
        if 'errors' in data:
            print(f"GraphQL Errors: {data['errors']}")
            return []
            
        gpu_types = data.get('data', {}).get('gpuTypes', [])
        
        results = []
        for gpu in gpu_types:
            lowest_price = gpu.get('lowestPrice')
            if lowest_price:
                # Only add if we successfully got price/stock info
                results.append({
                    'id': gpu['id'],
                    'displayName': gpu['displayName'],
                    'memory': gpu['memoryInGb'],
                    'stockStatus': lowest_price.get('stockStatus'),
                    'count': lowest_price.get('maxUnreservedGpuCount', 0),
                    'cloudType': 'secure' 
                })
        
        return results

    except Exception as e:
        print(f"Error fetching data: {e}")
        return []
