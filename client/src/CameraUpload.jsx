import React, { useRef } from 'react'

export default function CameraUpload(){
  const videoRef = useRef(null)
  const canvasRef = useRef(null)

  const startCamera = async () => {
    try{
      const stream = await navigator.mediaDevices.getUserMedia({video:true})
      videoRef.current.srcObject = stream
    }catch(e){
      alert('Camera error: ' + e)
    }
  }

  const capture = () => {
    const video = videoRef.current
    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    canvas.toBlob(blob => {
      const formData = new FormData()
      formData.append('image', blob, 'capture.jpg')
      fetch('/predict', {method:'POST', body: formData}).then(r=>r.json()).then(data=>{
        alert('Detections:' + JSON.stringify(data.detections))
      })
    }, 'image/jpeg')
  }

  return (
    <div>
      <video ref={videoRef} width={320} height={240} autoPlay playsInline></video>
      <br/>
      <button onClick={startCamera}>Start Camera</button>
      <button onClick={capture}>Capture</button>
      <canvas ref={canvasRef} width={320} height={240} style={{display:'none'}}></canvas>
    </div>
  )
}
