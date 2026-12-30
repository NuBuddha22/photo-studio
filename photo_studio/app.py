import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .media import media_type

IMAGE_FILTER = "Images (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff *.heic *.heif)"
VIDEO_FILTER = "Videos (*.mp4 *.mov *.avi *.mkv *.webm *.gif)"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Photo Studio")
        self.resize(1000, 700)
        self.current_pixmap = QPixmap()

        self.image_label = QLabel("Open an image or video to begin.")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(640, 360)
        self.video_widget = QVideoWidget()

        self.stack = QStackedWidget()
        self.stack.addWidget(self.image_label)
        self.stack.addWidget(self.video_widget)

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)
        self.player.errorOccurred.connect(self.show_player_error)
        self.player.playbackStateChanged.connect(self.update_playback_button)

        self.open_image_button = QPushButton("Open Image…")
        self.open_image_button.clicked.connect(self.open_image)
        self.open_video_button = QPushButton("Open Video…")
        self.open_video_button.clicked.connect(self.open_video)
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.toggle_playback)
        self.play_button.setEnabled(False)
        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stop_playback)
        self.stop_button.setEnabled(False)

        controls = QHBoxLayout()
        controls.addWidget(self.open_image_button)
        controls.addWidget(self.open_video_button)
        controls.addWidget(self.play_button)
        controls.addWidget(self.stop_button)
        controls.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(controls)
        layout.addWidget(self.stack, 1)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        self.statusBar().showMessage("Ready")

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", IMAGE_FILTER)
        if path:
            self.load_path(path)

    def open_video(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Video", "", VIDEO_FILTER)
        if path:
            self.load_path(path)

    def load_path(self, path):
        kind = media_type(path)
        if kind is None:
            QMessageBox.warning(self, "Unsupported file", "Choose an image or video file.")
            return

        self.player.stop()
        if kind == "image":
            pixmap = QPixmap(path)
            if pixmap.isNull():
                QMessageBox.warning(self, "Image error", f"Could not open image:\n{path}")
                return
            self.current_pixmap = pixmap
            self.stack.setCurrentWidget(self.image_label)
            self.update_image_pixmap()
            self.play_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            self.statusBar().showMessage(f"Image: {Path(path).name}")
            return

        self.current_pixmap = QPixmap()
        self.stack.setCurrentWidget(self.video_widget)
        self.player.setSource(QUrl.fromLocalFile(str(Path(path).resolve())))
        self.player.play()
        self.play_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.statusBar().showMessage(f"Video: {Path(path).name}")

    def update_image_pixmap(self):
        if self.current_pixmap.isNull():
            return
        self.image_label.setPixmap(
            self.current_pixmap.scaled(
                self.image_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_image_pixmap()

    def toggle_playback(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def stop_playback(self):
        self.player.stop()

    def update_playback_button(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.play_button.setText("Pause")
        else:
            self.play_button.setText("Play")

    def show_player_error(self, _error, error_string):
        self.statusBar().showMessage("Playback error")
        QMessageBox.warning(self, "Playback error", error_string)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Photo Studio")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
