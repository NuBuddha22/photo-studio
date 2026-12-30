from __future__ import annotations

import numpy as np
from PIL import Image
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .effects import (
    EFFECT_SPECS,
    PRESET_NAMES,
    Effect,
    apply_effects,
    create_effect,
    preset_effects,
    random_effects,
)


class EffectsPanel(QWidget):
    effects_changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.effects: list[Effect] = []
        self.label_to_kind = {spec.label: kind for kind, spec in EFFECT_SPECS.items()}
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        preset_group = QGroupBox("Effect presets")
        preset_layout = QVBoxLayout(preset_group)
        self.preset_selector = QComboBox()
        self.preset_selector.addItems(PRESET_NAMES)
        preset_layout.addWidget(self.preset_selector)
        preset_buttons = QHBoxLayout()
        apply_button = QPushButton("Apply")
        apply_button.clicked.connect(self.apply_preset)
        preset_buttons.addWidget(apply_button)
        randomize_button = QPushButton("Randomize")
        randomize_button.clicked.connect(self.randomize)
        preset_buttons.addWidget(randomize_button)
        preset_layout.addLayout(preset_buttons)
        clear_button = QPushButton("Clear Effects")
        clear_button.clicked.connect(self.clear_effects)
        preset_layout.addWidget(clear_button)
        layout.addWidget(preset_group)

        stack_group = QGroupBox("Effect Stack")
        stack_layout = QVBoxLayout(stack_group)
        self.effect_list = QListWidget()
        self.effect_list.currentRowChanged.connect(self.rebuild_parameters)
        stack_layout.addWidget(self.effect_list)
        list_buttons = QHBoxLayout()
        remove_button = QPushButton("Remove")
        remove_button.clicked.connect(self.remove_effect)
        list_buttons.addWidget(remove_button)
        up_button = QPushButton("Up")
        up_button.clicked.connect(lambda: self.move_effect(-1))
        list_buttons.addWidget(up_button)
        down_button = QPushButton("Down")
        down_button.clicked.connect(lambda: self.move_effect(1))
        list_buttons.addWidget(down_button)
        stack_layout.addLayout(list_buttons)
        add_row = QHBoxLayout()
        self.effect_selector = QComboBox()
        self.effect_selector.addItems(self.label_to_kind)
        add_row.addWidget(self.effect_selector, 1)
        add_button = QPushButton("Add")
        add_button.clicked.connect(self.add_effect)
        add_row.addWidget(add_button)
        stack_layout.addLayout(add_row)
        layout.addWidget(stack_group)

        params_group = QGroupBox("Parameters")
        self.params_layout = QFormLayout(params_group)
        layout.addWidget(params_group)
        layout.addStretch()
        self.rebuild_parameters()

    def selected_effect(self) -> Effect | None:
        index = self.effect_list.currentRow()
        if index < 0 or index >= len(self.effects):
            return None
        return self.effects[index]

    def set_effects(self, effects: list[Effect]) -> None:
        self.effects = list(effects)
        self.refresh()
        self.effects_changed.emit()

    def refresh(self) -> None:
        selected = self.effect_list.currentRow()
        self.effect_list.clear()
        for index, effect in enumerate(self.effects, start=1):
            self.effect_list.addItem(f"{index}. {EFFECT_SPECS[effect.kind].label}")
        if self.effects:
            index = selected if selected >= 0 else len(self.effects) - 1
            index = max(0, min(index, len(self.effects) - 1))
            self.effect_list.setCurrentRow(index)
        self.rebuild_parameters()

    def apply_preset(self) -> None:
        self.set_effects(preset_effects(self.preset_selector.currentText()))

    def randomize(self) -> None:
        self.set_effects(random_effects())

    def clear_effects(self) -> None:
        self.set_effects([])

    def add_effect(self) -> None:
        kind = self.label_to_kind[self.effect_selector.currentText()]
        self.effects.append(create_effect(kind))
        self.refresh()
        self.effect_list.setCurrentRow(len(self.effects) - 1)
        self.effects_changed.emit()

    def remove_effect(self) -> None:
        index = self.effect_list.currentRow()
        if index < 0:
            return
        del self.effects[index]
        self.refresh()
        self.effects_changed.emit()

    def move_effect(self, direction: int) -> None:
        index = self.effect_list.currentRow()
        destination = index + direction
        if index < 0 or not 0 <= destination < len(self.effects):
            return
        self.effects[index], self.effects[destination] = self.effects[destination], self.effects[index]
        self.refresh()
        self.effect_list.setCurrentRow(destination)
        self.effects_changed.emit()

    def rebuild_parameters(self, _row: int = -1) -> None:
        while self.params_layout.count():
            item = self.params_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        effect = self.selected_effect()
        if effect is None:
            self.params_layout.addRow(QLabel("Select an effect to adjust its parameters."))
            return
        for name, parameter in EFFECT_SPECS[effect.kind].parameters.items():
            spin = QDoubleSpinBox()
            spin.setRange(parameter.minimum, parameter.maximum)
            spin.setSingleStep(parameter.step)
            spin.setDecimals(2)
            spin.setValue(effect.params[name])
            spin.valueChanged.connect(
                lambda value, e=effect, n=name: self.update_parameter(e, n, float(value))
            )
            self.params_layout.addRow(parameter.label, spin)

    def update_parameter(self, effect: Effect, name: str, value: float) -> None:
        effect.params[name] = value
        self.effects_changed.emit()

    def apply_to_image(
        self,
        image: Image.Image,
        frame_index: int = 0,
        previous_image: Image.Image | None = None,
    ) -> Image.Image:
        return apply_effects(image, self.effects, frame_index, previous_image)

    def apply_to_array(
        self,
        array: np.ndarray,
        frame_index: int = 0,
        previous_array: np.ndarray | None = None,
    ) -> np.ndarray:
        if not self.effects:
            return array
        image = Image.fromarray(array)
        previous = Image.fromarray(previous_array) if previous_array is not None else None
        result = self.apply_to_image(image, frame_index, previous)
        return np.asarray(result)
