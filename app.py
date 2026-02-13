import cv2
import numpy as np
from flask import Flask, render_template, Response, request, jsonify
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import threading
import time

app = Flask(__name__)

# Global variables
camera = None
is_detecting = False
user_email = ""
user_name = ""
last_email_time = 0
EMAIL_COOLDOWN = 60  # Seconds between emails to avoid spamming

# Email Configuration
SENDER_EMAIL = "emergencyalertbysatya@gmail.com"
SENDER_PASSWORD = "fvuu zpbq bnmr fxgt"

def send_alert_email(target_email, detection_type):
    global last_email_time
    current_time = time.time()
    
    if current_time - last_email_time < EMAIL_COOLDOWN:
        return

    try:
        subject = f"EMERGENCY ALERT: {detection_type} Detected!"
        body = f"Hello {user_name},\n\nWARNING: {detection_type} has been detected in your area. Please take immediate action and stay safe.\n\nThis is an automated alert from your Fire & Smoke Detection System."

        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = target_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        text = msg.as_string()
        server.sendmail(SENDER_EMAIL, target_email, text)
        server.quit()
        
        print(f"Alert email sent to {target_email}")
        last_email_time = current_time
    except Exception as e:
        print(f"Failed to send email: {e}")

# Configurable thresholds
FIRE_THRESHOLD = 5000  # Number of pixels to consider as fire
SMOKE_THRESHOLD = 10000 # Number of pixels to consider as smoke
CONSECUTIVE_FRAMES = 10 # Number of frames detection must persist before alert

# State
fire_consecutive_count = 0
smoke_consecutive_count = 0
current_alert_status = "SAFE"

def detect_fire_smoke(frame):
    global user_email, fire_consecutive_count, smoke_consecutive_count, current_alert_status
    
    # Resize frame for faster processing and consistent pixel counts
    frame = cv2.resize(frame, (640, 480))
    blur = cv2.GaussianBlur(frame, (21, 21), 0)
    hsv = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV)
    
    # 1. Fire Detection (HSV)
    lower_fire = np.array([18, 50, 50], dtype="uint8")
    upper_fire = np.array([35, 255, 255], dtype="uint8")
    mask_fire = cv2.inRange(hsv, lower_fire, upper_fire)
    no_red = cv2.countNonZero(mask_fire)
    
    # 2. Smoke Detection (HSV - Grayish)
    # Smoke: Low saturation, variable value
    lower_smoke = np.array([0, 0, 100], dtype="uint8")
    upper_smoke = np.array([180, 50, 200], dtype="uint8")
    mask_smoke = cv2.inRange(hsv, lower_smoke, upper_smoke)
    no_smoke = cv2.countNonZero(mask_smoke)

    # Logic with Consecutive Frames Check
    detected_this_frame = False

    if no_red > FIRE_THRESHOLD:
        fire_consecutive_count += 1
        smoke_consecutive_count = 0 # Reset smoke counter if fire found
        if fire_consecutive_count > CONSECUTIVE_FRAMES:
            current_alert_status = "FIRE"
            if user_email:
                threading.Thread(target=send_alert_email, args=(user_email, "FIRE")).start()
            detected_this_frame = True
    else:
        fire_consecutive_count = 0

    if not detected_this_frame and no_smoke > SMOKE_THRESHOLD:
        smoke_consecutive_count += 1
        if smoke_consecutive_count > CONSECUTIVE_FRAMES:
            current_alert_status = "SMOKE"
            if user_email:
                threading.Thread(target=send_alert_email, args=(user_email, "SMOKE")).start()
            detected_this_frame = True
    elif not detected_this_frame:
        smoke_consecutive_count = 0
    
    if fire_consecutive_count <= CONSECUTIVE_FRAMES and smoke_consecutive_count <= CONSECUTIVE_FRAMES:
         current_alert_status = "SAFE"

    return current_alert_status

@app.route('/status')
def get_status():
    return jsonify({"status": current_alert_status})

def generate_frames():
    global camera
    if camera is None:
        camera = cv2.VideoCapture(0)
        
    while True:
        success, frame = camera.read()
        if not success:
            break
        else:
            detect_fire_smoke(frame) # Updates global state
            
            # Add status text to frame
            color = (0, 255, 0) # Green
            text = "SAFE"
            
            if current_alert_status == "FIRE":
                color = (0, 0, 255) # Red
                text = "FIRE DETECTED"
            elif current_alert_status == "SMOKE":
                color = (128, 128, 128) # Gray
                text = "SMOKE DETECTED"
                
            cv2.putText(frame, text, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2, cv2.LINE_AA)
            
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/detect')
def detect():
    return render_template('detect.html')

@app.route('/set_user', methods=['POST'])
def set_user():
    global user_email, user_name
    data = request.json
    user_email = data.get('email')
    user_name = data.get('name')
    return jsonify({"status": "success", "message": "User details saved"})

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
