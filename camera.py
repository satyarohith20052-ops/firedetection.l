
import cv2
import numpy as np

class VideoCamera(object):
    def __init__(self):
        self.video = cv2.VideoCapture(0)
        self.fire_detected = False
        self.consecutive_frames = 0

    def __del__(self):
        self.video.release()

    def get_frame(self):
        success, image = self.video.read()
        if not success:
            return None

        # Resize for faster processing
        image = cv2.resize(image, (640, 480))
        
        # Fire Detection Logic (HSV Thresholding)
        blur = cv2.GaussianBlur(image, (21, 21), 0)
        hsv = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV)
        
        # Lower and upper bounds for fire color (Red/Orange/Yellow)
        # Note: These values might need tuning based on lighting
        lower_fire = np.array([18, 50, 50], dtype="uint8")
        upper_fire = np.array([35, 255, 255], dtype="uint8")
        
        mask = cv2.inRange(hsv, lower_fire, upper_fire)
        
        # Count non-zero pixels in the mask to determine fire presence
        fire_pixels = cv2.countNonZero(mask)
        
        # Threshold for detection (adjust as needed)
        if fire_pixels > 500: # increased sensitivity threshold
            self.consecutive_frames += 1
            if self.consecutive_frames >= 10:
                self.fire_detected = True
                # Draw bounding box around fire area for visualization
                contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                for contour in contours:
                    if cv2.contourArea(contour) > 100:
                        x, y, w, h = cv2.boundingRect(contour)
                        cv2.rectangle(image, (x, y), (x+w, y+h), (0, 0, 255), 2)
                        cv2.putText(image, "FIRE DETECTED", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
        else:
            # Check for Smoke (Low Saturation, High Value)
            lower_smoke = np.array([0, 0, 100], dtype="uint8")
            upper_smoke = np.array([180, 50, 255], dtype="uint8")
            smoke_mask = cv2.inRange(hsv, lower_smoke, upper_smoke)
            smoke_pixels = cv2.countNonZero(smoke_mask)
            
            if smoke_pixels > 1000: # Smoke threshold
                self.consecutive_frames += 1
                if self.consecutive_frames >= 10: # Require 10 consecutive frames
                    self.fire_detected = True # Treat smoke as fire for alert purposes
                    contours, _ = cv2.findContours(smoke_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                    for contour in contours:
                        if cv2.contourArea(contour) > 200:
                            x, y, w, h = cv2.boundingRect(contour)
                            cv2.rectangle(image, (x, y), (x+w, y+h), (100, 100, 100), 2)
                            cv2.putText(image, "SMOKE DETECTED", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (100, 100, 100), 2)
            else:
                self.consecutive_frames = 0
                self.fire_detected = False

        # Encode frame to JPEG
        ret, jpeg = cv2.imencode('.jpg', image)
        return jpeg.tobytes()
        
    def is_fire_detected(self):
        return self.fire_detected
