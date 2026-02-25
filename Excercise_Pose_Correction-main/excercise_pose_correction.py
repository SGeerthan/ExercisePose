import streamlit as st
import cv2
import numpy as np
from ultralytics import YOLO
from collections import deque

# Load YOLO models
# 'best.pt' for Exercise Classification (Custom Model)
exercise_model = YOLO('best.pt')
# 'yolov8n-pose.pt' for Pose Estimation (Pre-trained)
pose_model = YOLO('yolov8n-pose.pt')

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
# Note: YOLOv8 Pose (COCO) does not track Toes (Indices 17-20 in some formats, but COCO stops at 16/Ankle).
# We will use Ankle as an approximation for Toe where necessary.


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
    
    # Extract keypoints
    left_shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
    left_elbow = keypoints[KEYPOINT_LEFT_ELBOW]
    left_wrist = keypoints[KEYPOINT_LEFT_WRIST]

    # Calculate angle
    left_elbow_angle = calculate_angle(
        left_shoulder,
        left_elbow,
        left_wrist
    )
    
    shoulder_elbow_alignment = abs(left_shoulder[1] - left_elbow[1])
    
    # Logic
    if left_elbow_angle < 10 or left_elbow_angle > 170:
        feedback = "Bad Form: Incorrect Elbow Angle"
    if shoulder_elbow_alignment > 120:
        feedback = "Bad Form: Shoulder-Elbow Alignment Off"
    
    # Visualization
    cv2.putText(frame, f"Elbow Angle: {int(left_elbow_angle)}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Shoulder-Elbow Alignment: {shoulder_elbow_alignment:.2f}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return feedback


# Function to check push-up form
def check_pushup_form(keypoints, frame):
    feedback = "Good Form"
    global prev_hip_y
    
    # Extract key landmarks
    knee = keypoints[KEYPOINT_LEFT_KNEE]
    ankle = keypoints[KEYPOINT_LEFT_ANKLE]
    hip = keypoints[KEYPOINT_LEFT_HIP]
    shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
    head = keypoints[KEYPOINT_NOSE]
    
    # Approximating Toe using Ankle (YOLO limitation)
    toe = ankle 

    # Push-up phase detection logic
    phase = "Up Phase"
    if prev_hip_y is not None:
        if hip[1] > prev_hip_y:  # Hip moving down
            phase = "Down Phase"
        else:  # Hip moving up
            phase = "Up Phase"
    prev_hip_y = hip[1]

    # Midpoint of ankle (Approx. for toe+ankle / 2)
    midpoint_y = ankle[1] 

    # Check for back straightness (Shoulder-Hip-Knee angle ~ 180deg)
    back_angle = calculate_angle(
        shoulder,  # Shoulder
        hip,       # Hip
        knee       # Knee
    )

    # Check the conditions for bad form
    if phase == "Up Phase":
        if knee[1] >= midpoint_y:  # Knees too low
            feedback = "Bad Form: Lift your knees"
        elif back_angle > 20 or back_angle < 0:  # Relaxed threshold for back straightness
            feedback = "Bad Form: Straighten your back"
    
    elif phase == "Down Phase":
        if knee[1] >= midpoint_y:  # Knees too low
            feedback = "Bad Form: Lift your knees"
        elif back_angle > 20 or back_angle < 0:  # Relaxed threshold for back straightness
            feedback = "Bad Form: Straighten your back"


    # Debugging Display
    cv2.putText(frame, f"Phase: {phase}", (10, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Knee Y: {int(knee[1])}, Midpoint Y: {int(midpoint_y)}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Hip Y: {int(hip[1])}, Head Y: {int(head[1])}", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Back Angle: {int(back_angle)}", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    return feedback


# Function to check squat form
def check_squat_form(keypoints, frame):
    feedback = "Good Form"

    # Extract key points (x, y)
    left_shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
    left_hip = keypoints[KEYPOINT_LEFT_HIP]
    left_knee = keypoints[KEYPOINT_LEFT_KNEE]
    left_ankle = keypoints[KEYPOINT_LEFT_ANKLE]
    
    # Approximating Toe using Ankle (YOLO limitation)
    # Assuming vertical alignment for approximation, or just using ankle X
    left_toe = left_ankle

    # Unpack (x, y) values
    shoulder_x, shoulder_y = left_shoulder
    hip_x, hip_y = left_hip
    knee_x, knee_y = left_knee
    ankle_x, ankle_y = left_ankle
    toe_x, toe_y = left_toe

    # Calculate horizontal and vertical shoulder-hip distances
    shoulder_hip_horizontal_distance = abs(shoulder_x - hip_x)
    shoulder_hip_vertical_distance = abs(shoulder_y - hip_y)

    # Calculate angles
    back_angle = calculate_angle([shoulder_x, shoulder_y], [hip_x, hip_y], [ankle_x, ankle_y])
    hip_knee_ankle_angle = calculate_angle([hip_x, hip_y], [knee_x, knee_y], [ankle_x, ankle_y])

    # Check knee-toe alignment
    knee_toe_distance = knee_x - toe_x

    # Standing position
    if back_angle < 50 and hip_knee_ankle_angle < 30:
        feedback = "Good Form: Standing Position"

    # Shoulders ahead of knees
    elif shoulder_x > knee_x + 20:  # Correct logic here
        feedback = "Bad Form: Shoulders Ahead of Knees"

    # Squatting position logic
    elif 90 <= hip_knee_ankle_angle <= 160:
        if back_angle < 60:
            feedback = "Bad Form: Keep Back Straight"
        elif knee_toe_distance < -20:
            feedback = "Bad Form: Knees Past Toes"
        else:
            feedback = "Good Form: Squatting"

    # Deep squat logic
    elif hip_knee_ankle_angle > 160:
        if back_angle < 60:
            feedback = "Bad Form: Keep Back Straight"
        elif knee_toe_distance < -20:
            feedback = "Bad Form: Knees Past Toes"
        else:
            feedback = "Good Form: Deep Squat"

    # Debugging Information
    cv2.putText(frame, f"Back Angle: {int(back_angle)}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Hip-Knee-Ankle: {int(hip_knee_ankle_angle)}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (255, 255, 255), 1)
    cv2.putText(frame, f"Knee-Toe Dist: {knee_toe_distance:.2f}", (10, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (255, 255, 255), 1)
    cv2.putText(frame, f"Shoulder-Hip H. Dist: {shoulder_hip_horizontal_distance:.2f}", (10, 160), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Shoulder-Hip V. Dist: {shoulder_hip_vertical_distance:.2f}", (10, 180), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    return feedback


# Streamlit App
st.title("Real-Time Exercise Feedback")
st.sidebar.title("Settings")
video_source = st.sidebar.selectbox("Select Video Source", ("DroidCam USB", "Webcam", "Upload Video"))
if video_source == "DroidCam USB":
    st.sidebar.write("Ensure DroidCam is running and connected via USB.")
    cap = cv2.VideoCapture(1)
elif video_source == "Webcam":
    cap = cv2.VideoCapture(0)
elif video_source == "Upload Video":
    uploaded_file = st.sidebar.file_uploader("Upload a Video", type=["mp4", "avi"])
    if uploaded_file:
        temp_file = "temp_video.mp4"
        with open(temp_file, "wb") as f:
            f.write(uploaded_file.read())
        cap = cv2.VideoCapture(temp_file)

if st.sidebar.button("Start"):
    if 'cap' in locals() and cap and cap.isOpened():
        st_frame = st.empty()
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # 1. Exercise Classification
            results = exercise_model(frame)
            if len(results[0].boxes):
                sorted_boxes = sorted(results[0].boxes, key=lambda x: x.conf, reverse=True)
                class_id = int(sorted_boxes[0].cls)
                exercise_type = {0: 'bicep curl', 1: 'push-up', 2: 'squat'}.get(class_id, 'Unknown')
            else:
                exercise_type = 'Unknown'
            
            # 2. Pose Estimation (YOLOv8 Pose)
            pose_results = pose_model(frame, verbose=False)
            feedback = "Unknown"
            
            # Check if any person is detected
            if hasattr(pose_results[0], 'keypoints') and pose_results[0].keypoints is not None and pose_results[0].keypoints.shape[1] > 0:
                # Get keypoints for the first detected person
                # shape: (1, 17, 2) or (1, 17, 3) -> we want (17, 2)
                keypoints_tensor = pose_results[0].keypoints.xy[0] 
                
                if keypoints_tensor.shape[0] > 0: # Ensure we have keypoints
                    keypoints = keypoints_tensor.cpu().numpy()
                    
                    if exercise_type == "bicep curl":
                        feedback = check_bicep_curl_form(keypoints, frame)
                        
                        # Extra logic from original Code
                        try:
                            shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
                            elbow = keypoints[KEYPOINT_LEFT_ELBOW]
                            wrist = keypoints[KEYPOINT_LEFT_WRIST]
                            hip = keypoints[KEYPOINT_LEFT_HIP]
                            
                            elbow_position_buffer.append((elbow[0], elbow[1]))
                            
                            if abs(shoulder[0] - hip[0]) > 20 or abs(shoulder[1] - hip[1]) > 20:
                                feedback = "Bad Form: Keep your back straight"

                            if abs(elbow[0] - hip[0]) > 100:
                                feedback = "Bad Form: Keep your elbows closer to your body"

                            if len(elbow_position_buffer) > 1:
                                prev_elbow = elbow_position_buffer[-2]
                                distance_moved = np.linalg.norm(np.array([elbow[0] - prev_elbow[0], elbow[1] - prev_elbow[1]]))
                                if distance_moved > 15:
                                    feedback = "Bad Form: Elbow is moving too much"
                                else:
                                    feedback = "Good Form: Elbow is stationary"

                            elbow_angle = calculate_angle(shoulder, elbow, wrist)
                            
                            cv2.putText(frame, f"Elbow: {int(elbow_angle)}", (int(elbow[0]), int(elbow[1]) - 20),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

                        except IndexError:
                             pass

                    elif exercise_type == "push-up":
                        feedback = check_pushup_form(keypoints, frame)
                    elif exercise_type == "squat":
                        feedback = check_squat_form(keypoints, frame)
                    
                    # Draw Skeleton using YOLO's built-in plotter or custom
                    # frame = pose_results[0].plot() # This overwrites existing overlays
                    # So we use the plot method on a copy or just rely on our text overlays.
                    # Let's manually draw the skeleton for consistency with previous look if needed, 
                    # but pose_results[0].plot() is very convenient.
                    # However, plot() returns a new image.
                    # Let's use plot() and then draw our text on top of it.
                    annotated_frame = pose_results[0].plot()
                    # We continue to use 'frame' for text overlays in previous functions,
                    # but those functions modify 'frame' in-place.
                    # Since we passed 'frame' to check functions, it has text.
                    # But plot() creates a NEW image with skeleton.
                    # Better approach: Draw skeleton first (if possible) or use plot() as base.
                    
                    # To keep it simple and working:
                    # 1. Get plotted frame from YOLO
                    frame = pose_results[0].plot()
                    # 2. Re-run feedback logic to draw text on THIS new frame?
                    # No, that's inefficient.
                    
                    # Alternative: Pass the plotted frame to the check functions?
                    # Yes.
                    
                    # Refined flow:
                    # 1. Run inference
                    # 2. Get plotted frame
                    # 3. Pass plotted frame to check_form functions
                    
            
            # Refined Loop Implementation
            # 1. Pose Inference
            pose_results = pose_model(frame, verbose=False)
            
            # 2. Get Base Image with Skeleton
            if hasattr(pose_results[0], 'keypoints') and pose_results[0].keypoints is not None and pose_results[0].keypoints.shape[1] > 0:
                display_frame = pose_results[0].plot()
                keypoints = pose_results[0].keypoints.xy[0].cpu().numpy()
            else:
                display_frame = frame.copy()
                keypoints = None

            # 3. Run Logic & Draw Overlays on display_frame
            if keypoints is not None and exercise_type != 'Unknown':
                 if exercise_type == "bicep curl":
                    feedback = check_bicep_curl_form(keypoints, display_frame)
                    # (Insert the extra bicep logic again here if strictly needed, or refactor into function in next step)
                    # For now, relying on the function.
                    
                    # Re-adding the extra bicep checks that were inline before
                    try:
                        shoulder = keypoints[KEYPOINT_LEFT_SHOULDER]
                        elbow = keypoints[KEYPOINT_LEFT_ELBOW]
                        wrist = keypoints[KEYPOINT_LEFT_WRIST]
                        hip = keypoints[KEYPOINT_LEFT_HIP]
                        
                        elbow_position_buffer.append((elbow[0], elbow[1]))
                        
                         # logic repeats... let's rely on what's in the function for now logic is complex.
                         # The inline logic had "stationary" checks which the function didn't. 
                         # I will move the "stationary" check INTO check_bicep_curl_form to clean this up?
                         # Or just append it here.
                        if len(elbow_position_buffer) > 1:
                                prev_elbow = elbow_position_buffer[-2]
                                distance_moved = np.linalg.norm(np.array([elbow[0] - prev_elbow[0], elbow[1] - prev_elbow[1]]))
                                if distance_moved > 15:
                                    feedback = "Bad Form: Elbow is moving too much" # Overwrite
                    except:
                        pass

                 elif exercise_type == "push-up":
                    feedback = check_pushup_form(keypoints, display_frame)
                 elif exercise_type == "squat":
                    feedback = check_squat_form(keypoints, display_frame)

            cv2.putText(display_frame, f"Exercise: {exercise_type}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            color = (0, 255, 0) if "Good Form" in feedback else (0, 0, 255)
            cv2.putText(display_frame, feedback, (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
            st_frame.image(display_frame, channels="BGR", use_column_width=True)
            
        cap.release()
    else:
        st.error("No video source selected or invalid file!")
