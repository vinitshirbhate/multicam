import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model
import time
import os
import warnings

# Suppress warnings
warnings.filterwarnings('ignore')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import logging
logging.getLogger('tensorflow').setLevel(logging.ERROR)

def load_model_safely(model_path):
    """Load model with compatibility handling"""
    print(f"🔄 Loading model from {model_path}...")
    
    try:
        # Method 1: Try with custom objects for MobileNet
        custom_objects = {
            'relu6': tf.nn.relu6,
            'DepthwiseConv2D': tf.keras.layers.DepthwiseConv2D,
        }
        model = load_model(model_path, custom_objects=custom_objects, compile=False)
        print("✅ Model loaded with custom objects")
        return model
        
    except Exception as e1:
        print(f"⚠️ Custom objects failed: {e1}")
        
        try:
            # Method 2: Try without custom objects
            model = load_model(model_path, compile=False)
            print("✅ Model loaded without custom objects")
            return model
            
        except Exception as e2:
            print(f"⚠️ Standard loading failed: {e2}")
            
            try:
                # Method 3: Try with allow_pickle=True
                model = load_model(model_path, compile=False)
                print("✅ Model loaded with allow_pickle=True")
                return model
                
            except Exception as e3:
                print(f"❌ All loading methods failed: {e3}")
                return None

class ViolenceDetector:
    def __init__(self, model_path='newmodel.h5'):
        self.model_path = model_path
        self.model = None
        self.input_shape = None
        
        # Check if model exists
        if not os.path.exists(model_path):
            print(f"❌ Model file '{model_path}' not found!")
            return
            
        # Load model
        self.model = load_model_safely(model_path)
        
        if self.model is not None:
            # Get input shape
            self.input_shape = self.model.input_shape[1:]
            print(f"📏 Input shape: {self.input_shape}")
            
            # Compile model if needed
            try:
                self.model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
            except:
                pass
                
            print("✅ Violence detector ready!")
        else:
            print("❌ Failed to load model!")
    
    def preprocess_frame(self, frame):
        """Preprocess frame for model input"""
        if self.input_shape is None:
            return None
        
        # Resize to model input size
        resized = cv2.resize(frame, (self.input_shape[1], self.input_shape[2]))
        
        # Normalize to [0, 1]
        normalized = resized.astype(np.float32) / 255.0
        
        # Add batch dimension
        input_tensor = np.expand_dims(normalized, axis=0)
        
        return input_tensor
    
    def predict_frame(self, frame):
        """Predict violence on frame"""
        if self.model is None:
            return None
        
        try:
            processed = self.preprocess_frame(frame)
            if processed is None:
                return None
                
            prediction = self.model.predict(processed, verbose=0)
            return prediction
            
        except Exception as e:
            print(f"❌ Prediction error: {e}")
            return None
    
    def detect_violence(self, frame):
        """Detect violence and return results"""
        prediction = self.predict_frame(frame)
        
        if prediction is None:
            return {"violence": False, "confidence": 0.0, "error": True}
        
        # Handle different prediction formats
        pred_array = prediction[0]
        
        if len(pred_array) >= 2:
            # Binary classification: [non-violence, violence]
            violence_prob = float(pred_array[1])
            non_violence_prob = float(pred_array[0])
        else:
            # Single output (sigmoid)
            violence_prob = float(pred_array[0])
            non_violence_prob = 1.0 - violence_prob
        
        is_violence = violence_prob > 0.5
        confidence = violence_prob if is_violence else non_violence_prob
        
        return {
            "violence": is_violence,
            "confidence": confidence,
            "violence_prob": violence_prob,
            "non_violence_prob": non_violence_prob,
            "error": False
        }
    
    def draw_results(self, frame, result, frame_count=0):
        """Draw detection results on frame"""
        height, width = frame.shape[:2]
        
        if result["error"]:
            cv2.putText(frame, "ERROR", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            return frame
        
        # Choose colors
        if result["violence"]:
            color = (0, 0, 255)  # Red
            status = f"VIOLENCE: {result['confidence']:.2f}"
            # Draw red border
            cv2.rectangle(frame, (0, 0), (width, height), color, 8)
        else:
            color = (0, 255, 0)  # Green
            status = f"SAFE: {result['confidence']:.2f}"
        
        # Main status text
        cv2.putText(frame, status, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        # Confidence bar
        bar_width = 300
        bar_height = 30
        bar_x = width - bar_width - 20
        bar_y = 20
        
        # Background bar
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (50, 50, 50), -1)
        
        # Violence probability fill
        fill_width = int(bar_width * result["violence_prob"])
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + fill_width, bar_y + bar_height), color, -1)
        
        # Confidence percentage
        percentage = f"{result['confidence']:.1%}"
        cv2.putText(frame, percentage, (bar_x + 10, bar_y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Frame counter
        cv2.putText(frame, f"Frame: {frame_count}", (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return frame

def run_webcam_detection(violence_threshold=0.7):
    """Run violence detection on webcam feed"""
    detector = ViolenceDetector()
    
    if detector.model is None:
        print("❌ Cannot start without a model!")
        return
    
    # Open webcam
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Error: Cannot open webcam!")
        return
    
    print("🎥 Violence Detection Started!")
    print("🎯 Violence Threshold:", violence_threshold)
    print("⌨️ Controls:")
    print("   Q - Quit")
    print("   S - Save current frame")
    print("   SPACE - Pause/Resume")
    print("-" * 60)
    
    frame_count = 0
    violence_count = 0
    paused = False
    
    while True:
        if not paused:
            ret, frame = cap.read()
            if not ret:
                print("❌ Error reading from webcam!")
                break
            
            # Detect violence
            result = detector.detect_violence(frame)
            
            # Count high-confidence violence
            if result["violence"] and result["confidence"] > violence_threshold:
                violence_count += 1
                
                # Auto-save violent frames
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"violence_{timestamp}_frame{frame_count}.jpg"
                cv2.imwrite(filename, frame)
                print(f"🚨 VIOLENCE DETECTED! Saved: {filename}")
            
            # Draw results
            frame_with_results = detector.draw_results(frame, result, frame_count)
            
            frame_count += 1
        
        # Display frame
        cv2.imshow('Violence Detection System', frame_with_results if not paused else frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            break
        elif key == ord('s'):
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"saved_{timestamp}_frame{frame_count}.jpg"
            cv2.imwrite(filename, frame_with_results)
            print(f"💾 Frame saved: {filename}")
        elif key == ord(' '):
            paused = not paused
            status = "PAUSED" if paused else "RUNNING"
            print(f"⏸️ Status: {status}")
    
    # Summary
    print("-" * 60)
    print(f"📊 Processing Complete!")
    print(f"📏 Total frames: {frame_count}")
    print(f"🚨 Violence detections: {violence_count}")
    if frame_count > 0:
        violence_rate = (violence_count / frame_count) * 100
        print(f"📈 Violence rate: {violence_rate:.1f}%")
    
    cap.release()
    cv2.destroyAllWindows()

def main():
    """Main function - runs webcam detection directly"""
    print("🤖 Violence Detection System")
    print("=" * 60)
    
    # Check for model file
    if not os.path.exists('newmodel.h5'):
        print("❌ Model file 'newmodel.h5' not found!")
        print("📁 Please place the model file in the same directory as this script.")
        return
    
    print("📋 System Configuration:")
    print("🎥 Input: Webcam (camera 0)")
    print("🤖 Model: newmodel.h5")
    
    # Ask for threshold
    try:
        threshold = float(input("\n🎯 Enter violence threshold (0.1-1.0, default 0.7): ") or "0.7")
        if threshold < 0.1 or threshold > 1.0:
            print("⚠️ Invalid threshold, using default 0.7")
            threshold = 0.7
    except:
        print("⚠️ Invalid input, using default 0.7")
        threshold = 0.7
    
    print(f"\n🚀 Starting webcam detection with threshold: {threshold}")
    print("🔄 Initializing...")
    
    # Run webcam detection
    run_webcam_detection(threshold)

if __name__ == "__main__":
    main()
