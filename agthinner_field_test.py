from datetime import datetime
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PyQt5.QtCore import Qt, QTimer
from picamera2 import Picamera2
from picamera2.previews.qt import QGlPicamera2
from picamera2.encoders import H264Encoder
from picamera2.outputs import FfmpegOutput
from libcamera import Transform
import sys
from agthinner_mobile import MobileServer

class FieldTest(QWidget):
    def __init__(self):
        super().__init__()
        self.folder = Path.home() / 'AgThinner_Captures'
        self.folder.mkdir(exist_ok=True)
        self.recording = False
        self.count = 0
        self.camera = Picamera2()
        self.camera.configure(self.camera.create_video_configuration(
            main={'size': (2028, 1520), 'format': 'YUV420'},
            lores={'size': (640, 480), 'format': 'YUV420'},
            transform=Transform(hflip=True, vflip=True),
            controls={'FrameRate': 30}, buffer_count=6))
        self.setWindowTitle('AgThinner Field Test v0.2')
        self.setStyleSheet('QWidget {background:#171c19;color:white;} QPushButton {background:#356b40;border-radius:8px;padding:14px;font-size:22px;} QLabel {font-size:18px;}')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6,6,6,6)
        title = QLabel('AgThinner | Field Test v0.2')
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        self.preview = QGlPicamera2(self.camera, keep_ar=True)
        layout.addWidget(self.preview, 1)
        row = QHBoxLayout()
        self.photo = QPushButton('Snapshot')
        self.photo.clicked.connect(self.snapshot)
        row.addWidget(self.photo)
        self.video = QPushButton('Record')
        self.video.clicked.connect(self.toggle_video)
        row.addWidget(self.video)
        layout.addLayout(row)
        self.status = QLabel('Ready | 180° | Photos: 0')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        exit_button = QPushButton('Exit')
        exit_button.clicked.connect(self.close)
        layout.addWidget(exit_button)
        self.preview.done_signal.connect(self.snapshot_done)
        self.mobile = MobileServer(self)
        self.camera.post_callback = self.mobile.camera_callback
        self.camera.start()
        self.mobile.start()
        self.mobile_timer = QTimer(self)
        self.mobile_timer.timeout.connect(self.mobile.update_status)
        self.mobile_timer.start(500)
    def filename(self, suffix):
        return self.folder / (datetime.now().strftime('%Y%m%d_%H%M%S_%f') + suffix)
    def snapshot(self):
        try:
            self.photo.setEnabled(False)
            self.status.setText('Capturing photo...')
            path = self.filename('.jpg')
            self.camera.capture_file(
                str(path),
                wait=False,
                signal_function=self.preview.signal_done
            )
        except Exception as exc:
            self.photo.setEnabled(True)
            self.status.setText(f'Photo error: {exc}')

    def snapshot_done(self, job):
        try:
            self.camera.wait(job)
            self.count += 1
            self.status.setText(f'Saved photo | Photos: {self.count}')
        except Exception as exc:
            self.status.setText(f'Photo error: {exc}')
        finally:
            self.photo.setEnabled(True)
    def toggle_video(self):
        try:
            if self.recording:
                self.camera.stop_encoder()
                self.recording = False
                self.video.setText('Record')
                self.video.setStyleSheet('')
                self.photo.setEnabled(True)
                self.status.setText(f'Video saved | Photos: {self.count}')
            else:
                self.encoder = H264Encoder(bitrate=8000000)
                self.output = FfmpegOutput(str(self.filename('.mp4')), audio=False)
                self.camera.start_encoder(self.encoder, self.output)
                self.recording = True
                self.video.setText('Stop video')
                self.video.setStyleSheet('background:#a33333;')
                self.photo.setEnabled(False)
                self.status.setText('Recording video...')
        except Exception as exc:
            self.status.setText(f'Video error: {exc}')
    def closeEvent(self, event):
        try:
            if self.recording:
                self.camera.stop_encoder()
            self.camera.stop()
        finally:
            event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = FieldTest()
    window.showFullScreen()
    sys.exit(app.exec_())
