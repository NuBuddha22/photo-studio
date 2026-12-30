import numpy as np
from PySide6.QtGui import QImage, QPixmap


def pixmap_to_array(pixmap: QPixmap) -> np.ndarray:
    image = pixmap.toImage().convertToFormat(QImage.Format.Format_RGB888)
    width = image.width()
    height = image.height()
    bytes_per_line = image.bytesPerLine()
    data = image.bits().tobytes()
    rows = np.frombuffer(data, dtype=np.uint8).reshape(height, bytes_per_line)
    return rows[:, : width * 3].reshape(height, width, 3).copy()


def array_to_pixmap(array: np.ndarray) -> QPixmap:
    rgb = np.ascontiguousarray(array, dtype=np.uint8)
    height, width, _ = rgb.shape
    image = QImage(rgb.tobytes(), width, height, width * 3, QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(image)
