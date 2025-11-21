import requests
import json
import sys

def test_translation(target_lang):
    url = 'http://localhost:5000/translate'
    headers = {'Content-Type': 'application/json'}
    data = {
        'content': '1\n00:00:01,000 --> 00:00:05,000\nHello world',
        'target_language': target_lang
    }
    
    print(f"Testing translation to {target_lang}...")
    try:
        with requests.post(url, headers=headers, json=data, stream=True) as r:
            for line in r.iter_lines():
                if line:
                    decoded_line = line.decode('utf-8')
                    if decoded_line.startswith('data: '):
                        json_data = json.loads(decoded_line[6:])
                        print(json_data)
                        if json_data.startswith('[RESULT]'):
                            print("Translation successful!")
                            return True
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    # Test French
    if test_translation('fr'):
        print("French test passed.")
    else:
        print("French test failed.")
        sys.exit(1)
