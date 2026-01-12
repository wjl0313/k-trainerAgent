"""
Quick test to check K-Storyboard connectivity
"""
import requests
import json

print("Testing K-Storyboard connectivity...")
print("=" * 50)

# Test 1: Check if port 8198 is responding
print("\n[Step 1] Testing basic connectivity...")
test_urls = [
    "http://localhost:8198/",
    "http://localhost:8198/api/",
    "http://127.0.0.1:8198/",
]

connected = False
for url in test_urls:
    try:
        print(f"\nTesting: {url}")
        response = requests.get(url, timeout=2)
        print(f"  ✅ Status: {response.status_code}")
        print(f"  Response preview: {response.text[:100]}")
        connected = True
        break
    except requests.exceptions.ConnectionError:
        print(f"  ❌ Connection refused")
    except Exception as e:
        print(f"  ❌ Error: {type(e).__name__}: {e}")

if not connected:
    print("\n" + "=" * 50)
    print("❌ K-Storyboard is NOT running!")
    print("\nPlease start it in a new terminal:")
    print("  cd e:\\K-S\\K-Storyboard")
    print("  python manage.py runserver 0.0.0.0:8198")
    print("\nThen run this test again.")
    exit(1)

# Test 2: Test SeeDream API endpoint
print("\n" + "=" * 50)
print("\n[Step 2] Testing SeeDream API endpoint...")

api_url = "http://localhost:8198/api/seeddream/generate/"
payload = {
    'prompt': '测试图片',
    'projectName': 'test',
    'shotNumber': 1,
    'imageRatio': '3:4'
}

print(f"\nPOST {api_url}")
print(f"Payload: {json.dumps(payload, ensure_ascii=False)}")

try:
    response = requests.post(
        api_url,
        json=payload,
        headers={'Content-Type': 'application/json'},
        timeout=10
    )
    print(f"\n✅ Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code == 200:
        print("\n✅ SUCCESS! SeeDream API is working!")
    elif response.status_code == 404:
        print("\n❌ 404 Not Found - URL path issue")
        print("Check Django URL configuration")
    else:
        print(f"\n⚠️  Unexpected status code: {response.status_code}")
        
except Exception as e:
    print(f"\n❌ Request failed: {type(e).__name__}: {e}")

print("\n" + "=" * 50)
