import threading
import time
import cv2
from flask import Flask, Response, jsonify
from PyQt5.QtCore import QObject, pyqtSignal, Qt, QTimer

PAGE = '''<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>AgThinner</title><style>body{background:#171c19;color:white;font-family:Arial;text-align:center;margin:12px}img{width:100%;max-width:800px;border-radius:8px}button{width:100%;padding:18px;margin:6px 0;border:0;border-radius:8px;background:#356b40;color:white;font-size:22px}button:disabled{opacity:.4}#record{background:#a33333}#stop{background:#555}</style></head><body><h2>AgThinner | Mobile v0.3</h2><p id="status">Connecting...</p><img id="preview"><button id="photo">Take Snapshot</button><button id="record">Start Recording</button><button id="stop">Stop Recording</button><p id="count"></p><script>
async function sendCommand(a){try{let response=await fetch('/api/'+a,{method:'POST'});if(!response.ok)throw new Error('HTTP '+response.status);await update()}catch(e){document.getElementById('status').textContent='Connection lost'}}
async function update(){try{let r=await fetch('/api/status',{cache:'no-store'});let s=await r.json();document.getElementById('status').textContent=s.status;document.getElementById('count').textContent='Photos: '+s.photos;document.getElementById('photo').disabled=!s.photo_enabled||s.recording;document.getElementById('record').disabled=s.recording||!s.photo_enabled;document.getElementById('stop').disabled=!s.recording}catch(e){document.getElementById('status').textContent='Connection lost';for(let id of ['photo','record','stop'])document.getElementById(id).disabled=true}}
const p=document.getElementById('preview');function refresh(){p.src='/frame.jpg?t='+Date.now()}p.onload=()=>setTimeout(refresh,250);p.onerror=()=>setTimeout(refresh,1000);refresh();update();setInterval(update,1000);

document.getElementById('photo').addEventListener('click', () => sendCommand('snapshot'));
document.getElementById('record').addEventListener('click', () => sendCommand('record'));
document.getElementById('stop').addEventListener('click', () => sendCommand('stop'));
</script></body></html>'''

class MobileServer(QObject):
    command = pyqtSignal(str)
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.app = Flask(__name__)
        self.lock = threading.Lock()
        self.jpeg = None
        self.last_frame = 0
        self.last_viewer = 0
        self.state = {}
        self.command.connect(self.execute, Qt.QueuedConnection)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_status)
        self.app.add_url_rule('/', 'home', lambda: PAGE)
        self.app.add_url_rule('/frame.jpg', 'frame', self.frame)
        self.app.add_url_rule('/api/status', 'status', self.status)
        self.app.add_url_rule('/api/<action>', 'action', self.action, methods=['POST'])
    def start(self):
        self.update_status()
        self.timer.start(250)
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        self.app.run(host='0.0.0.0', port=5001, threaded=True, use_reloader=False)
    def update_status(self):
        w = self.window
        self.state = dict(status=w.status.text(), photos=w.count, recording=w.recording, photo_enabled=w.photo.isEnabled())
    def execute(self, action):
        w = self.window
        if action == 'snapshot' and w.photo.isEnabled() and not w.recording:
            w.snapshot()
        elif action == 'record' and not w.recording and w.photo.isEnabled():
            w.toggle_video()
        elif action == 'stop' and w.recording:
            w.toggle_video()
        self.update_status()
    def action(self, action):
        if action not in ('snapshot', 'record', 'stop'):
            return jsonify(error='Invalid command'), 400
        self.command.emit(action)
        return jsonify(accepted=True)
    def status(self):
        return jsonify(self.state)
    def frame(self):
        self.last_viewer = time.monotonic()
        with self.lock:
            jpeg = self.jpeg
        if jpeg is None:
            return Response(status=503)
        return Response(jpeg, mimetype='image/jpeg', headers={'Cache-Control':'no-store'})
    def camera_callback(self, request):
        now = time.monotonic()
        if now - self.last_viewer > 3 or now - self.last_frame < .25:
            return
        self.last_frame = now
        try:
            frame = request.make_array('lores')
            frame = cv2.cvtColor(frame, cv2.COLOR_YUV2BGR_I420)
            ok, jpg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 65])
            if ok:
                with self.lock:
                    self.jpeg = jpg.tobytes()
        except Exception as exc:
            print('Mobile preview error:', exc)
