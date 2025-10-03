import { useState, useEffect } from 'react'
import './App.css'

interface Camera {
  ip: string
  id: string
}

interface Detection {
  confidence: number
  bbox: number[]
  timestamp: number
}

interface DetectionModalData {
  confidence: number
  timestamp: number
  frame: string
  snapshot?: string
  detection_count?: number
}

function App() {
  const [cameras, setCameras] = useState<Camera[]>([])
  const [ipInput, setIpInput] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [modalData, setModalData] = useState<DetectionModalData | null>(null)
  const [highConfidenceAlerts, setHighConfidenceAlerts] = useState<{[key: string]: boolean}>({})

  const addCamera = async () => {
    const ip = ipInput.trim()
    if (!ip) return

    try {
      const response = await fetch('http://localhost:8080/add_camera', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ ip }),
      })

      const data = await response.json()
      
      if (!cameras.some(camera => camera.ip === ip)) {
        const newCamera: Camera = {
          ip,
          id: Date.now().toString(),
        }
        setCameras([...cameras, newCamera])
      }
    } catch (error) {
      console.error('Error adding camera:', error)
    }

    setIpInput('')
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      addCamera()
    }
  }

  // Poll every 2 seconds for detections
  useEffect(() => {
    if (cameras.length === 0) return
    
    const checkDetections = async () => {
      for (const camera of cameras) {
        try {
          console.log('Checking detections for camera:', camera.ip)
          const response = await fetch(`http://localhost:8080/get_detections/${encodeURIComponent(camera.ip)}`)
          const data = await response.json()
          console.log('Detection data:', data)
          
          if (data.has_alert) {
            console.log('High confidence alert detected!')
            setHighConfidenceAlerts(prev => ({
              ...prev,
              [camera.id]: true
            }))
          }
        } catch (error) {
          console.error('Error checking detections:', error)
        }
      }
    }

    const interval = setInterval(checkDetections, 2000)
    return () => clearInterval(interval)
  }, [cameras])

  const openModal = async (camera: Camera) => {
    console.log('Opening modal for camera:', camera.ip)
    try {
      const response = await fetch(`http://localhost:8080/get_detections/${encodeURIComponent(camera.ip)}`)
      const data = await response.json()
      console.log('Modal detection data:', data)
      
      if (data.has_alert && data.detection) {
        console.log('Creating modal data:', data.detection)
        const detectionData: DetectionModalData = {
          confidence: data.detection.confidence,
          timestamp: data.detection.timestamp,
          frame: `http://localhost:8080/video_feed/${encodeURIComponent(camera.ip)}`,
          snapshot: data.detection.snapshot,
          detection_count: data.detection.detection_count
        }
        setModalData(detectionData)
        setModalOpen(true)
        console.log('Modal opened successfully')
        
        // Clear the alert after opening modal
        setHighConfidenceAlerts(prev => ({
          ...prev,
          [camera.id]: false
        }))
      } else {
        console.log('No detection data available or has_alert is false')
      }
    } catch (error) {
      console.error('Error opening modal:', error)
    }
  }

  const closeModal = () => {
    setModalOpen(false)
    setModalData(null)
  }

  // Test function to simulate high confidence alert
  const testAlert = (camera: Camera) => {
    console.log('Testing alert for camera:', camera.ip)
        const testDetection: DetectionModalData = {
          confidence: 0.87,
          timestamp: Date.now() / 1000,
          frame: `http://localhost:8080/video_feed/${encodeURIComponent(camera.ip)}`,
          snapshot: null,
          detection_count: 999
        }
    setModalData(testDetection)
    setModalOpen(true)
    console.log('Test modal opened')
  }

  return (
    <div className="app">
      <div className="container">
        <h1>Multi Mobile IP Camera Grid</h1>
        
        <div className="controls">
          <input 
            type="text" 
            value={ipInput}
            onChange={(e) => setIpInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Enter IP Camera URL (e.g. http://192.168.1.2:8080/video)"
            className="ip-input"
          />
          <button onClick={addCamera} className="add-button">
            Add Camera
          </button>
        </div>

        <div className="grid">
          {cameras.map((camera) => (
            <div key={camera.id} className="card">
              <h3>{camera.ip}</h3>
              <img 
                src={`http://localhost:8080/video_feed/${encodeURIComponent(camera.ip)}`} 
                alt="Camera Feed"
                className="camera-feed"
                onError={(e) => {
                  const img = e.target as HTMLImageElement
                  img.src = 'data:{image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjMTEzIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJtb25vc3BhY2UiIGZvbnQtc2l6ZT0iMTgiIGZpbGw9IiM2NjYiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGR5PSIuM2VtIj5ObyBmZWVkPC90ZXh0Pjwvc3ZnPg=='
                }}
              />
              
              {/* High Confidence Alert Button */}
              {highConfidenceAlerts[camera.id] && (
                <button 
                  className="alert-button"
                  onClick={() => openModal(camera)}
                >
                  🚨 HIGH CONFIDENCE ALERT!
                </button>
              )}
              
              {/* Debug info */}
              <div className="debug-info">
                Alert Status: {highConfidenceAlerts[camera.id] ? 'ON' : 'OFF'}
                <br />
                <button 
                  className="test-button"
                  onClick={() => testAlert(camera)}
                  style={{marginTop: '0.25rem', padding: '0.25rem 0.5rem', fontSize: '0.7rem'}}
                >
                  TEST MODAL
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Detection Modal */}
        {modalOpen && modalData && (
          <div className="modal-overlay" onClick={closeModal}>
            <div className="modal-content" onClick={(e) => e.stopPropagation()}>
              <div className="modal-header">
                <h2>High Confidence Detection Alert</h2>
                <button className="close-button" onClick={closeModal}>×</button>
              </div>
              
              <div className="modal-body">
                <div className="detection-info">
                  <div className="info-item">
                    <strong>Confidence:</strong> {(modalData.confidence * 100).toFixed(2)}%
                  </div>
                  <div className="info-item">
                    <strong>Detection Time:</strong> {new Date(modalData.timestamp * 1000).toLocaleString()}
                  </div>
                  {modalData.detection_count && (
                    <div className="info-item">
                      <strong>Detection #:</strong> {modalData.detection_count}
                    </div>
                  )}
                </div>
                
                {/* Show snapshot if available, otherwise show live frame */}
                {modalData.snapshot ? (
                  <div className="detection-snapshot">
                    <h3>📸 Detection Snapshot:</h3>
                    <div className="snapshot-container">
                      <img 
                        src={`data:image/jpeg;base64,${modalData.snapshot}`}
                        alt="Detection Snapshot"
                        className="modal-frame snapshot-frame"
                      />
                      <div className="snapshot-label">
                        📷 This is the exact frame when the detection occurred
                      </div>
                    </div>
                    
                    <div className="live-frame-section">
                      <h4>🔴 Live Feed (for comparison):</h4>
                      <img 
                        src={modalData.frame} 
                        alt="Live Camera Feed"
                        className="modal-frame live-frame"
                      />
                    </div>
                  </div>
                ) : (
                  <div className="detection-frame">
                    <h3>Live Camera Feed:</h3>
                    <img 
                      src={modalData.frame} 
                      alt="Camera Feed"
                      className="modal-frame"
                    />
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {cameras.length === 0 && (
          <div className="empty-state">
            <p>No cameras added yet. Add your first camera using the input above.</p>
          </div>
        )}
      </div>
    </div>
  )
}

export default App
