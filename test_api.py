import urllib.request
import json

url = 'http://127.0.0.1:8000/analyze'
payload = {'code': 'def foo():\n    print("bar")', 'language': 'Python'}
headers = {'Content-Type': 'application/json'}

try:
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    with urllib.request.urlopen(req) as response:
        result = response.read().decode('utf-8')
        print("Response:", result)
except Exception as e:
    print("Error:", e)
