
import sys

try:
    import mediapipe as mp
    print(f"MediaPipe version: {mp.__version__}")
    print(f"MediaPipe file: {mp.__file__}")
    
    try:
        import mediapipe.python.solutions
        print("Successfully imported mediapipe.python.solutions")
    except ImportError as e:
        print(f"Failed to import mediapipe.python.solutions: {e}")

    try:
        mp_pose = mp.solutions.pose
        print("Successfully accessed mp.solutions.pose")
    except AttributeError as e:
        print(f"Caught expected AttributeError: {e}")
        print(f"Dir(mp): {dir(mp)}")
except Exception as e:
    print(f"Caught unexpected error: {e}")
    sys.exit(1)
