import requests
import base64
import json
import cv2
import numpy as np

def test_api():
    # URL of the Flask API
    url = 'http://localhost:5000/process_frame'

    # Create a dummy image (black frame) for testing
    # In a real scenario, you'd load an actual image of someone exercising
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    _, buffer = cv2.imencode('.jpg', img)
    img_base64 = base64.b64encode(buffer).decode('utf-8')

    payload = {
        'image': f"data:image/jpeg;base64,{img_base64}"
    }

    try:
        print("Sending request to API...")
        response = requests.post(url, json=payload)
        
        if response.status_code == 200:
            print("API responded successfully!")
            result = response.json()
            print(f"Exercise Type: {result.get('exercise_type')}")
            print(f"Feedback: {result.get('feedback')}")
            print(f"Status: {result.get('status')}")
            if 'annotated_image' in result:
                print("Annotated image received.")
        else:
            print(f"API failed with status code: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the API. Make sure app_flask.py is running.")

if __name__ == '__main__':
    test_api()
