import requests
import dotenv
import json
import os

# Load environment variables
dotenv.load_dotenv()

# Configuration
BASE_URL = "http://localhost:8000/"
API_KEY = os.getenv("MASTER_KEY")
HEADERS = {"Authorization": f"{API_KEY}"}

def test_rankings():
    print(f"Testing Rankings API at {BASE_URL}users/scores/rankings")
    print(f"Using API Key: {API_KEY[:4]}..." if API_KEY else "No API Key found!")
    try:
        response = requests.get(
            f"{BASE_URL}users/scores/rankings", 
            headers=HEADERS
        )
        
        if response.status_code == 200:
            rankings = response.json()
            print(f"\n✅ Success! Found {len(rankings)} participants.\n")
            print(json.dumps(rankings, indent=2))
            
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"\n❌ Request failed: {e}")

if __name__ == "__main__":
    test_rankings()
