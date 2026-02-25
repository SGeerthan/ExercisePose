from flask import Flask, request, jsonify
from flask_cors import CORS
import cv2
import numpy as np
from ultralytics import YOLO
import base64

app = Flask(__name__)
CORS(app)

# Load models once
exercise_model = YOLO('best.pt')
pose_model = YOLO('yolov8n-pose.pt')

# -------- helper --------
def calculate_angle(a, b, c):
    ab = np.array([b[0]-a[0], b[1]-a[1]])
    bc = np.array([c[0]-b[0], c[1]-b[1]])
    dot = np.dot(ab, bc)
    mag = np.linalg.norm(ab)*np.linalg.norm(bc)
    if mag == 0:
        return 0
    return np.degrees(np.arccos(dot/mag))

def analyze_frame(frame):

    # exercise classification
    results = exercise_model(frame)

    if len(results[0].boxes):
        cid = int(results[0].boxes[0].cls)
        exercise = {0:"bicep curl",1:"push-up",2:"squat"}.get(cid,"Unknown")
    else:
        exercise = "Unknown"

    # pose
    pose = pose_model(frame, verbose=False)

    feedback = "No person detected"

    if pose[0].keypoints is not None:

        annotated = pose[0].plot()

        feedback = "Form analysis active"

    else:
        annotated = frame

    # encode image
    _, buffer = cv2.imencode('.jpg', annotated)
    img_base64 = base64.b64encode(buffer).decode()

    return exercise, feedback, img_base64

@app.route("/analyze", methods=["POST"])
def analyze():

    data = request.json["image"]

    img = base64.b64decode(data.split(',')[1])
    npimg = np.frombuffer(img, np.uint8)
    frame = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    exercise, feedback, img = analyze_frame(frame)

    return jsonify({
        "exercise": exercise,
        "feedback": feedback,
        "image": img
    })

if __name__ == "__main__":
    app.run(debug=True)
