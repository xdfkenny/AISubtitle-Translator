import requests, json

url = 'http://127.0.0.1:5000/test_ai'
payload = {
    'sample': 'Hello world',
    'target_language': 'es'
}

response = requests.post(url, json=payload)
print('Status code:', response.status_code)
print('Response body:', response.text)
