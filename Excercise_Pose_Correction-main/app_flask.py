from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from ultralytics import YOLO
from collections import deque
import base64
import os
import cv2
import numpy as np

app = Flask(__name__)
CORS(app)

# Load YOLO models
exercise_model = YOLO('best.pt')
pose_model = YOLO('yolov8n-pose.pt')

# Initialize Camera Singleton
cap = cv2.VideoCapture(0)

def get_camera():
    global cap
    if cap is None or not cap.isOpened():
        cap = cv2.VideoCapture(0)
    return cap


# Initialize buffers for angles and elbow positions
angle_buffer = deque(maxlen=10)
elbow_position_buffer = deque(maxlen=10)

# Global variable for push-up tracking
prev_hip_y = None

# YOLO Keypoint Indices (COCO Format)
KEYPOINT_NOSE = 0
KEYPOINT_LEFT_SHOULDER = 5
KEYPOINT_LEFT_ELBOW = 7
KEYPOINT_LEFT_WRIST = 9
KEYPOINT_LEFT_HIP = 11
KEYPOINT_LEFT_KNEE = 13
KEYPOINT_LEFT_ANKLE = 15


# Global status for streaming
latest_exercise = "None"
latest_feedback = "Waiting..."
latest_status = "Idle"

# Function to calculate the angle between three points

def calculate_angle(a, b, c):
    ab = np.array([b[0] - a[0], b[1] - a[1]])
    bc = np.array([c[0] - b[0], c[1] - b[1]])
    dot_product = np.dot(ab, bc)
    mag_ab = np.linalg.norm(ab)
    mag_bc = np.linalg.norm(bc)
    if mag_ab == 0 or mag_bc == 0:
        return 0
    angle = np.degrees(np.arccos(dot_product / (mag_ab * mag_bc)))
    return angle

# Function to check bicep curl form
def check_bicep_curl_form(keypoints, frame):
    feedback = "Good Form"
    
    left_shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
    left_elbow = keypoints[KEYPOINT_LEFT_ELBOW]
    left_wrist = keypoints[KEYPOINT_LEFT_WRIST]

    left_elbow_angle = calculate_angle(left_shoulder, left_elbow, left_wrist)
    shoulder_elbow_alignment = abs(left_shoulder[1] - left_elbow[1])
    
    if left_elbow_angle < 10 or left_elbow_angle > 170:
        feedback = "Bad Form: Incorrect Elbow Angle"
    if shoulder_elbow_alignment > 120:
        feedback = "Bad Form: Shoulder-Elbow Alignment Off"
    
    cv2.putText(frame, f"Elbow Angle: {int(left_elbow_angle)}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Shoulder-Elbow Alignment: {shoulder_elbow_alignment:.2f}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return feedback

# Function to check push-up form
def check_pushup_form(keypoints, frame):
    feedback = "Good Form"
    global prev_hip_y
    
    knee = keypoints[KEYPOINT_LEFT_KNEE]
    ankle = keypoints[KEYPOINT_LEFT_ANKLE]
    hip = keypoints[KEYPOINT_LEFT_HIP]
    shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
    head = keypoints[KEYPOINT_NOSE]
    
    toe = ankle 
    phase = "Up Phase"
    if prev_hip_y is not None:
        if hip[1] > prev_hip_y:
            phase = "Down Phase"
        else:
            phase = "Up Phase"
    prev_hip_y = hip[1]

    midpoint_y = ankle[1] 
    back_angle = calculate_angle(shoulder, hip, knee)

    if phase == "Up Phase":
        if knee[1] >= midpoint_y:
            feedback = "Bad Form: Lift your knees"
        elif back_angle > 20 or back_angle < 0:
            feedback = "Bad Form: Straighten your back"
    elif phase == "Down Phase":
        if knee[1] >= midpoint_y:
            feedback = "Bad Form: Lift your knees"
        elif back_angle > 20 or back_angle < 0:
            feedback = "Bad Form: Straighten your back"

    cv2.putText(frame, f"Phase: {phase}", (10, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Knee Y: {int(knee[1])}, Midpoint Y: {int(midpoint_y)}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Hip Y: {int(hip[1])}, Head Y: {int(head[1])}", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Back Angle: {int(back_angle)}", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return feedback

# Function to check squat form
def check_squat_form(keypoints, frame):
    feedback = "Good Form"

    left_shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
    left_hip = keypoints[KEYPOINT_LEFT_HIP]
    left_knee = keypoints[KEYPOINT_LEFT_KNEE]
    left_ankle = keypoints[KEYPOINT_LEFT_ANKLE]
    left_toe = left_ankle

    shoulder_x, shoulder_y = left_shoulder
    hip_x, hip_y = left_hip
    knee_x, knee_y = left_knee
    ankle_x, ankle_y = left_ankle
    toe_x, toe_y = left_toe

    shoulder_hip_horizontal_distance = abs(shoulder_x - hip_x)
    shoulder_hip_vertical_distance = abs(shoulder_y - hip_y)
    back_angle = calculate_angle([shoulder_x, shoulder_y], [hip_x, hip_y], [ankle_x, ankle_y])
    hip_knee_ankle_angle = calculate_angle([hip_x, hip_y], [knee_x, knee_y], [ankle_x, ankle_y])
    knee_toe_distance = knee_x - toe_x

    if back_angle < 50 and hip_knee_ankle_angle < 30:
        feedback = "Good Form: Standing Position"
    elif shoulder_x > knee_x + 20:
        feedback = "Bad Form: Shoulders Ahead of Knees"
    elif 90 <= hip_knee_ankle_angle <= 160:
        if back_angle < 60:
            feedback = "Bad Form: Keep Back Straight"
        elif knee_toe_distance < -20:
            feedback = "Bad Form: Knees Past Toes"
        else:
            feedback = "Good Form: Squatting"
    elif hip_knee_ankle_angle > 160:
        if back_angle < 60:
            feedback = "Bad Form: Keep Back Straight"
        elif knee_toe_distance < -20:
            feedback = "Bad Form: Knees Past Toes"
        else:
            feedback = "Good Form: Deep Squat"

    cv2.putText(frame, f"Back Angle: {int(back_angle)}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Hip-Knee-Ankle: {int(hip_knee_ankle_angle)}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Knee-Toe Dist: {knee_toe_distance:.2f}", (10, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return feedback

def process_single_frame(frame):
    # 1. Exercise Classification
    results = exercise_model(frame, verbose=False)
    exercise_type = 'Unknown'
    if len(results[0].boxes):
        sorted_boxes = sorted(results[0].boxes, key=lambda x: x.conf, reverse=True)
        class_id = int(sorted_boxes[0].cls)
        exercise_type = {0: 'bicep curl', 1: 'push-up', 2: 'squat'}.get(class_id, 'Unknown')

    # 2. Pose Estimation
    pose_results = pose_model(frame, verbose=False)
    feedback = "Waiting for detection..."
    
    if hasattr(pose_results[0], 'keypoints') and pose_results[0].keypoints is not None and len(pose_results[0].keypoints.xy) > 0:
        display_frame = pose_results[0].plot()
        keypoints = pose_results[0].keypoints.xy[0].cpu().numpy()

        if len(keypoints) > 0 and exercise_type != 'Unknown':
            if exercise_type == "bicep curl":
                feedback = check_bicep_curl_form(keypoints, display_frame)
                try:
                    shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
                    elbow = keypoints[KEYPOINT_LEFT_ELBOW]
                    wrist = keypoints[KEYPOINT_LEFT_WRIST]
                    hip = keypoints[KEYPOINT_LEFT_HIP]
                    
                    elbow_position_buffer.append((elbow[0], elbow[1]))
                    if len(elbow_position_buffer) > 1:
                        prev_elbow = elbow_position_buffer[-2]
                        distance_moved = np.linalg.norm(np.array([elbow[0] - prev_elbow[0], elbow[1] - prev_elbow[1]]))
                        if distance_moved > 15:
                            feedback = "Bad Form: Elbow is moving too much"
                except Exception:
                    pass
            elif exercise_type == "push-up":
                feedback = check_pushup_form(keypoints, display_frame)
            elif exercise_type == "squat":
                feedback = check_squat_form(keypoints, display_frame)

            cv2.putText(display_frame, f"Exercise: {exercise_type}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            color = (0, 255, 0) if "Good Form" in feedback else (0, 0, 255)
            cv2.putText(display_frame, feedback, (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        return display_frame, exercise_type, feedback
    else:
        return frame, exercise_type, feedback

@app.route('/process_frame', methods=['POST'])
def process_frame():
    data = request.json
    if 'image' not in data:
        return jsonify({'error': 'No image provided'}), 400

    # Decode base64 image
    try:
        img_data = base64.b64decode(data['image'].split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        display_frame, exercise_type, feedback = process_single_frame(frame)

        # Encode result frame back to base64
        _, buffer = cv2.imencode('.jpg', display_frame)
        encoded_image = base64.b64encode(buffer).decode('utf-8')

        return jsonify({
            'exercise_type': exercise_type,
            'feedback': feedback,
            'status': 'Good' if "Good Form" in feedback else 'Bad',
            'annotated_image': f"data:image/jpeg;base64,{encoded_image}"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/get_status')
def get_status():
    global latest_exercise, latest_feedback, latest_status
    return jsonify({
        'exercise_type': latest_exercise,
        'feedback': latest_feedback,
        'status': latest_status
    })

def generate_frames():
    camera = get_camera()
    while True:
        success, frame = camera.read()
        if not success:
            # Try once to re-initialize if frame grab fails
            camera.release()
            camera = cv2.VideoCapture(0)
            success, frame = camera.read()
            if not success: break
        
        global latest_exercise, latest_feedback, latest_status
        display_frame, exercise_type, feedback = process_single_frame(frame)
        latest_exercise = exercise_type
        latest_feedback = feedback
        latest_status = 'Good' if "Good Form" in feedback else 'Bad'
        
        ret, buffer = cv2.imencode('.jpg', display_frame)

        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
