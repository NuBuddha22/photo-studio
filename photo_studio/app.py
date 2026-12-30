import sys
from pathlib import Path

import numpy as np
from PIL import Image
from PySide6.QtCore import QEvent, Qt, QTimer, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .effects_panel import EffectsPanel
from .image_processing import (
    FILTER_NAMES,
    crop_image as crop_array,
    flip_image as flip_array,
    process_image,
    resize_image as resize_array,
    rotate90 as rotate90_array,
    rotate_image as rotate_array,
)
from .media import Media, export_media, load_video, media_type
from .qt_image import array_to_pixmap, pixmap_to_array

IMAGE_FILTER = "Images (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff *.heic *.heif)"
VIDEO_FILTER = "Videos (*.mp4 *.mov *.avi *.mkv *.webm *.gif)"
DEFAULT_ADJUSTMENTS = {
    "brightness": 0,
    "contrast": 100,
    "saturation": 100,
    "temperature": 0,
    "tint": 0,
    "vignette": 0,
}


class CropDialog(QDialog):
    def __init__(self, width, height, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Crop Image")

        self.left_spin = QSpinBox()
        self.left_spin.setRange(0, max(0, width - 1))
        self.top_spin = QSpinBox()
        self.top_spin.setRange(0, max(0, height - 1))
        self.right_spin = QSpinBox()
        self.right_spin.setRange(1, width)
        self.right_spin.setValue(width)
        self.bottom_spin = QSpinBox()
        self.bottom_spin.setRange(1, height)
        self.bottom_spin.setValue(height)

        form = QFormLayout(self)
        form.addRow("Left", self.left_spin)
        form.addRow("Top", self.top_spin)
        form.addRow("Right", self.right_spin)
        form.addRow("Bottom", self.bottom_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def accept(self):
        if self.right_spin.value() <= self.left_spin.value() or self.bottom_spin.value() <= self.top_spin.value():
            QMessageBox.warning(
                self,
                "Invalid crop",
                "Right must be greater than left, and bottom must be greater than top.",
            )
            return
        super().accept()

    def rectangle(self):
        left = self.left_spin.value()
        top = self.top_spin.value()
        return left, top, self.right_spin.value() - left, self.bottom_spin.value() - top


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Photo Studio")
        self.resize(1200, 750)
        self.source_image = None
        self.current_pixmap = QPixmap()
        self.color_sliders = {}
        self.current_path: str | None = None
        self.current_kind: str | None = None
        self.effect_video_media: Media | None = None
        self.effect_video_index = 0
        self.effect_video_active = False

        self.image_label = QLabel("Open an image or video to begin.")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(640, 360)
        self.video_widget = QVideoWidget()
        self.video_widget.installEventFilter(self)
        self.image_label.installEventFilter(self)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.image_label)
        self.stack.addWidget(self.video_widget)

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)
        self.player.errorOccurred.connect(self.show_player_error)
        self.player.playbackStateChanged.connect(self.update_playback_button)

        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.timeout.connect(self.apply_image_preview)
        self.effect_video_timer = QTimer(self)
        self.effect_video_timer.timeout.connect(self.advance_effect_video)

        self.open_image_button = QPushButton("Open Image…")
        self.open_image_button.clicked.connect(self.open_image)
        self.open_video_button = QPushButton("Open Video…")
        self.open_video_button.clicked.connect(self.open_video)
        self.save_button = QPushButton("Save Picture…")
        self.save_button.clicked.connect(self.save_picture)
        self.save_button.setEnabled(False)
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.toggle_playback)
        self.play_button.setEnabled(False)
        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stop_playback)
        self.stop_button.setEnabled(False)
        self.export_button = QPushButton("Export…")
        self.export_button.clicked.connect(self.export_file)
        self.export_button.setEnabled(False)

        controls = QHBoxLayout()
        controls.addWidget(self.open_image_button)
        controls.addWidget(self.open_video_button)
        controls.addWidget(self.save_button)
        controls.addWidget(self.play_button)
        controls.addWidget(self.stop_button)
        controls.addWidget(self.export_button)
        controls.addStretch()

        self.filter_panel = self.create_filter_panel()
        self.effects_panel = EffectsPanel(self)
        self.effects_panel.effects_changed.connect(self.on_effects_changed)
        self.side_tabs = QTabWidget()
        self.side_tabs.addTab(self.filter_panel, "Filters")
        self.side_tabs.addTab(self.effects_panel, "Effects")
        self.side_tabs.hide()

        content = QHBoxLayout()
        content.addWidget(self.stack, 1)
        content.addWidget(self.side_tabs)

        layout = QVBoxLayout()
        layout.addLayout(controls)
        layout.addLayout(content, 1)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        self.statusBar().showMessage("Ready")

    def create_filter_panel(self):
        panel = QWidget()
        panel.setMaximumWidth(340)
        panel_layout = QVBoxLayout(panel)

        filter_group = QGroupBox("Real-time filters")
        filter_layout = QVBoxLayout(filter_group)
        self.filter_selector = QComboBox()
        self.filter_selector.addItems(FILTER_NAMES)
        self.filter_selector.currentTextChanged.connect(lambda _: self.schedule_preview())
        filter_layout.addWidget(self.filter_selector)

        slider_options = (
            ("brightness", "Brightness", -100, 100),
            ("contrast", "Contrast", 0, 200),
            ("saturation", "Saturation", 0, 200),
            ("temperature", "Temperature", -100, 100),
            ("tint", "Tint", -100, 100),
            ("vignette", "Vignette", 0, 100),
        )
        for name, label, minimum, maximum in slider_options:
            self.color_sliders[name] = self.add_color_slider(
                filter_layout,
                name,
                label,
                minimum,
                maximum,
            )
        panel_layout.addWidget(filter_group)

        edit_group = QGroupBox("Edit image")
        edit_layout = QGridLayout(edit_group)
        edit_buttons = (
            ("Rotate Left", lambda: self.change_source(rotate90_array, clockwise=False)),
            ("Rotate Right", lambda: self.change_source(rotate90_array, clockwise=True)),
            ("Flip Horizontal", lambda: self.change_source(flip_array, horizontal=True)),
            ("Flip Vertical", lambda: self.change_source(flip_array, horizontal=False)),
            ("Straighten…", self.straighten_image),
            ("Resize…", self.resize_image),
            ("Crop…", self.crop_image),
        )
        for index, (text, callback) in enumerate(edit_buttons):
            button = QPushButton(text)
            button.clicked.connect(callback)
            edit_layout.addWidget(button, index // 2, index % 2)
        panel_layout.addWidget(edit_group)

        reset_button = QPushButton("Reset Adjustments")
        reset_button.clicked.connect(self.reset_adjustments)
        panel_layout.addWidget(reset_button)
        panel_layout.addStretch()
        return panel

    def add_color_slider(self, layout, name, label, minimum, maximum):
        row = QHBoxLayout()
        row.addWidget(QLabel(label))
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maximum)
        slider.setValue(DEFAULT_ADJUSTMENTS[name])
        value_label = QLabel(str(DEFAULT_ADJUSTMENTS[name]))
        value_label.setMinimumWidth(40)
        row.addWidget(slider, 1)
        row.addWidget(value_label)
        layout.addLayout(row)
        slider.valueChanged.connect(lambda value: value_label.setText(str(value)))
        slider.valueChanged.connect(lambda _: self.schedule_preview())
        return slider

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", IMAGE_FILTER)
        if path:
            self.load_path(path)

    def open_video(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Video", "", VIDEO_FILTER)
        if path:
            self.load_path(path)

    def save_picture(self):
        if self.current_kind == "image" and self.source_image is not None:
            self.apply_image_preview()
        if self.current_pixmap.isNull():
            return
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Save Picture",
            "",
            "PNG (*.png);;JPEG (*.jpg *.jpeg)",
        )
        if not path:
            return
        if not Path(path).suffix:
            path += ".png" if selected_filter.startswith("PNG") else ".jpg"
        if not self.current_pixmap.save(path):
            QMessageBox.warning(self, "Save error", f"Could not save image:\n{path}")
            return
        self.statusBar().showMessage(f"Saved: {Path(path).name}")

    def eventFilter(self, watched, event):
        if (
            watched in (self.video_widget, self.image_label)
            and self.current_kind == "video"
            and event.type() == QEvent.Type.MouseButtonPress
        ):
            self.toggle_playback()
            return True
        return super().eventFilter(watched, event)

    def load_path(self, path):
        kind = media_type(path)
        if kind is None:
            QMessageBox.warning(self, "Unsupported file", "Choose an image or video file.")
            return

        resolved = str(Path(path).resolve())
        if kind == "image":
            pixmap = QPixmap(path)
            if pixmap.isNull():
                QMessageBox.warning(self, "Image error", f"Could not open image:\n{path}")
                return
            self.player.stop()
            self.effect_video_timer.stop()
            self.effect_video_active = False
            self.effect_video_media = None
            self.current_path = resolved
            self.current_kind = kind
            self.source_image = pixmap_to_array(pixmap)
            self.side_tabs.show()
            self.side_tabs.setCurrentWidget(self.filter_panel)
            self.stack.setCurrentWidget(self.image_label)
            self.reset_adjustments()
            self.save_button.setEnabled(True)
            self.play_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            self.export_button.setEnabled(True)
            self.statusBar().showMessage(f"Image: {Path(path).name}")
            return

        self.player.stop()
        self.source_image = None
        self.current_path = resolved
        self.current_kind = kind
        self.effect_video_media = None
        self.effect_video_active = False
        self.effect_video_timer.stop()
        self.save_button.setEnabled(False)
        self.current_pixmap = QPixmap()
        self.side_tabs.show()
        self.side_tabs.setCurrentWidget(self.effects_panel)
        self.stack.setCurrentWidget(self.video_widget)
        self.player.setSource(QUrl.fromLocalFile(resolved))
        self.player.play()
        self.play_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.export_button.setEnabled(True)
        self.statusBar().showMessage(f"Video: {Path(path).name}")
        self.update_effect_video_preview()

    def schedule_preview(self):
        if self.source_image is not None:
            self.preview_timer.start(150)

    def on_effects_changed(self):
        if self.current_kind == "video":
            self.update_effect_video_preview()
        else:
            self.schedule_preview()

    def render_image_with_effects(self):
        if self.source_image is None:
            return None
        settings = {name: slider.value() for name, slider in self.color_sliders.items()}
        processed = process_image(
            self.source_image,
            filter_name=self.filter_selector.currentText(),
            **settings,
        )
        return self.effects_panel.apply_to_array(processed)

    def apply_image_preview(self):
        processed = self.render_image_with_effects()
        if processed is None:
            return
        self.current_pixmap = array_to_pixmap(processed)
        self.stack.setCurrentWidget(self.image_label)
        self.update_image_pixmap()

    def update_effect_video_preview(self):
        if self.current_kind != "video" or not self.current_path:
            return
        if not self.effects_panel.effects:
            self.deactivate_effect_video_preview()
            return
        if self.effect_video_media is None or self.effect_video_media.source_path != self.current_path:
            try:
                self.effect_video_media = load_video(self.current_path)
            except Exception as exc:
                self.effect_video_active = False
                self.effect_video_timer.stop()
                self.stack.setCurrentWidget(self.video_widget)
                QMessageBox.warning(self, "Video effects preview", str(exc))
                return
            self.effect_video_index = 0
        self.effect_video_active = True
        self.stack.setCurrentWidget(self.image_label)
        self.render_effect_video_frame()
        self.sync_effect_video_timer()

    def deactivate_effect_video_preview(self):
        self.effect_video_timer.stop()
        self.effect_video_active = False
        if self.current_kind == "video":
            self.stack.setCurrentWidget(self.video_widget)

    def render_effect_video_frame(self):
        if not self.effect_video_active or self.effect_video_media is None:
            return
        frames = self.effect_video_media.frames
        if not frames:
            return
        self.effect_video_index = min(self.effect_video_index, len(frames) - 1)
        frame = frames[self.effect_video_index]
        previous = frames[self.effect_video_index - 1] if self.effect_video_index > 0 else None
        result = self.effects_panel.apply_to_image(frame, self.effect_video_index, previous)
        self.current_pixmap = array_to_pixmap(np.asarray(result))
        self.stack.setCurrentWidget(self.image_label)
        self.update_image_pixmap()

    def sync_effect_video_timer(self):
        if not self.effect_video_active or self.effect_video_media is None:
            self.effect_video_timer.stop()
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            delay = max(20, round(1000 / max(self.effect_video_media.fps, 1)))
            self.effect_video_timer.start(delay)
        else:
            self.effect_video_timer.stop()

    def advance_effect_video(self):
        if not self.effect_video_active or self.effect_video_media is None:
            return
        frame_count = len(self.effect_video_media.frames)
        if not frame_count:
            return
        self.effect_video_index = (self.effect_video_index + 1) % frame_count
        self.render_effect_video_frame()

    def change_source(self, operation, *args, **kwargs):
        if self.source_image is None:
            return
        self.source_image = operation(self.source_image, *args, **kwargs)
        self.apply_image_preview()

    def straighten_image(self):
        if self.source_image is None:
            return
        angle, accepted = QInputDialog.getDouble(
            self,
            "Straighten Image",
            "Rotation angle (degrees):",
            0.0,
            -180.0,
            180.0,
            2,
        )
        if accepted and angle != 0:
            self.change_source(rotate_array, angle)

    def resize_image(self):
        if self.source_image is None:
            return
        height, width = self.source_image.shape[:2]
        new_width, accepted = QInputDialog.getInt(
            self,
            "Resize Image",
            "Width:",
            width,
            1,
            10000,
        )
        if not accepted:
            return
        new_height, accepted = QInputDialog.getInt(
            self,
            "Resize Image",
            "Height:",
            height,
            1,
            10000,
        )
        if accepted:
            self.change_source(resize_array, new_width, new_height)

    def crop_image(self):
        if self.source_image is None:
            return
        height, width = self.source_image.shape[:2]
        dialog = CropDialog(width, height, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            x, y, width, height = dialog.rectangle()
            self.change_source(crop_array, x, y, width, height)

    def reset_adjustments(self):
        for name, slider in self.color_sliders.items():
            slider.setValue(DEFAULT_ADJUSTMENTS[name])
        self.filter_selector.setCurrentText("None")
        self.apply_image_preview()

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

    def export_file(self):
        if not self.current_path or not self.current_kind:
            QMessageBox.information(self, "Nothing to export", "Open an image or video first.")
            return
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export media",
            "",
            "PNG (*.png);;JPEG (*.jpg);;GIF (*.gif);;MP4 (*.mp4)",
        )
        if not path:
            return
        destination = Path(path)
        if not destination.suffix:
            if "GIF" in selected_filter:
                destination = destination.with_suffix(".gif")
            elif "MP4" in selected_filter:
                destination = destination.with_suffix(".mp4")
            elif "JPEG" in selected_filter:
                destination = destination.with_suffix(".jpg")
            else:
                destination = destination.with_suffix(".png")
        self.statusBar().showMessage("Exporting...")
        try:
            if self.current_kind == "image":
                rendered = self.render_image_with_effects()
                if rendered is None:
                    return
                media = Media("image", self.current_path, [Image.fromarray(rendered)], 1.0)
                export_media(media, [], destination)
            else:
                media = load_video(self.current_path)
                current_frame = self.effect_video_index if self.effect_video_active else 0
                export_media(media, self.effects_panel.effects, destination, current_frame)
        except Exception as exc:
            self.statusBar().showMessage("Export failed")
            QMessageBox.warning(self, "Export failed", str(exc))
            return
        self.statusBar().showMessage(f"Exported: {destination.name}")

    def toggle_playback(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()
        self.sync_effect_video_timer()

    def stop_playback(self):
        self.effect_video_timer.stop()
        self.player.stop()
        if self.effect_video_active:
            self.effect_video_index = 0
            self.render_effect_video_frame()

    def update_playback_button(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.play_button.setText("Pause")
        else:
            self.play_button.setText("Play")
        if hasattr(self, "effect_video_timer"):
            self.sync_effect_video_timer()

    def show_player_error(self, _error, error_string):
        self.statusBar().showMessage("Playback error")
        QMessageBox.warning(self, "Playback error", error_string)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Photo Studio")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
