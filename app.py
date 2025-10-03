import cv2
from flask import Flask, render_template, Response, request, jsonify
from flask_cors import CORS
from multiprocessing import Process, Manager
import time
import torch
from ultralytics import YOLO
import base64
import numpy as np

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

model = YOLO('best.pt')

def gen_frames(ip, streams):
    cap = cv2.VideoCapture(ip)
    
    global model
    
    while True:
        success, frame = cap.read()
        if not success:
            time.sleep(1)
            continue
        
        # Run YOLO detection
        results = model(frame)
        
        # Draw red boxes around detected objects (confidence > 0.50)
        detection_data = []
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # Get box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    confidence = float(box.conf[0].cpu().numpy())
                    
                    # Only draw boxes if confidence > 0.50
                    if confidence > 0.50:
                        # Draw red rectangle (BGR format: Blue, Green, Red)
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                        
                        # Add confidence text
                        label = f"{confidence:.2f}"
                        cv2.putText(frame, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                    
                    # Collect detection data for high confidence alerts (> 0.75)
                    if confidence > 0.75:
                        print(f"!!! HIGH CONFIDENCE DETECTION: {confidence:.2f} for IP {ip}")
                        
                        # Capture snapshot of the frame with detection
                        frame_copy = frame.copy()
                        # Draw bounding box on snapshot
                        cv2.rectangle(frame_copy, (x1, y1), (x2, y2), (0, 0, 255), 2)
                        cv2.putText(frame_copy, f"{confidence:.2f}", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                        
                        # Convert frame to base64 for storage
                        _, buffer = cv2.imencode('.jpg', frame_copy)
                        frame_base64 = base64.b64encode(buffer).decode('utf-8')
                        
                        detection_data.append({
                            'confidence': confidence,
                            'bbox': [int(x1), int(y1), int(x2), int(y2)],
                            'timestamp': time.time(),
                            'snapshot': frame_base64,  # Base64 encoded snapshot
                            'detection_count': len(detection_data) + 1
                        })
        
        # Store detection data for modal
        if detection_data:
            print(f"Storing {len(detection_data)} detections for IP {ip}")
            streams[f"{ip}_detections"] = detection_data
        
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        streams[ip] = frame

def mjpeg_stream(ip, streams):
    while True:
        frame = streams.get(ip, None)
        if frame:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        else:
            time.sleep(0.1)

# ----------------- ROUTES -----------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add_camera', methods=['POST'])
def add_camera():
    ip = request.json.get('ip')
    streams = app.config['streams']
    if ip not in streams:
        streams[ip] = None
        p = Process(target=gen_frames, args=(ip, streams))
        p.daemon = True
        p.start()
    return jsonify({"status": "started", "ip": ip})

@app.route('/video_feed/<path:ip>')
def video_feed(ip):
    streams = app.config['streams']
    return Response(mjpeg_stream(ip, streams),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/get_detections/<path:ip>')
def get_detections(ip):
    streams = app.config['streams']
    detections_key = f"{ip}_detections"
    
    print(f"Checking detections for IP: {ip}")
    print(f"Detection key: {detections_key}")
    print(f"Available keys: {list(streams.keys())}")
    
    if detections_key in streams and streams[detections_key]:
        print(f"Found detections: {streams[detections_key]}")
        # Get the most recent detection
        latest_detection = streams[detections_key][-1]
        return jsonify({"detection": latest_detection, "has_alert": True})
    else:
        print("No detections found")
        return jsonify({"detection": None, "has_alert": False})

# ----------------- MAIN -----------------
if __name__ == '__main__':
    manager = Manager()
    streams = manager.dict()
    app.config['streams'] = streams
    app.run(host='0.0.0.0', port=8080, debug=True)
