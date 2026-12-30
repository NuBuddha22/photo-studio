from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from .effects import (
    EFFECT_SPECS,
    PRESET_NAMES,
    Effect,
    apply_effects,
    create_effect,
    preset_effects,
    random_effects,
)
from .media import Media, export_media, load_image, load_video


class PhotoStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.media: Media | None = None
        self.effects: list[Effect] = []
        self.selected_index: int | None = None
        self.current_frame = 0
        self.playing = False
        self._photo: ImageTk.PhotoImage | None = None
        self._play_after: str | None = None
        self._preview_after: str | None = None
        self.status_var = tk.StringVar(value="Open an image or video to begin.")
        self.preset_var = tk.StringVar(value="Original")
        self.effect_kind_var = tk.StringVar()
        self._build_ui()
        self.refresh_effect_list()
        self.show_placeholder()

    def _build_ui(self) -> None:
        self.root.title("Photo Studio")
        self.root.geometry("1200x800")
        self.root.minsize(960, 640)
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(self.root, padding=8)
        toolbar.grid(row=0, column=0, columnspan=3, sticky="ew")
        ttk.Button(toolbar, text="Open Image", command=self.open_image).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Open Video", command=self.open_video).pack(side="left", padx=4)
        self.play_button = ttk.Button(toolbar, text="Play", command=self.toggle_playback)
        self.play_button.pack(side="left", padx=4)
        ttk.Button(toolbar, text="Export", command=self.export).pack(side="left", padx=4)

        left = ttk.Frame(self.root, padding=8)
        left.grid(row=1, column=0, sticky="ns")
        center = tk.Frame(self.root, background="#111111")
        center.grid(row=1, column=1, sticky="nsew")
        right = ttk.Frame(self.root, padding=8)
        right.grid(row=1, column=2, sticky="ns")

        ttk.Label(left, text="Presets").pack(anchor="w")
        self.preset_box = ttk.Combobox(
            left,
            textvariable=self.preset_var,
            values=PRESET_NAMES,
            state="readonly",
        )
        self.preset_box.pack(fill="x", pady=(0, 4))
        ttk.Button(left, text="Apply Preset", command=self.apply_preset).pack(fill="x")
        ttk.Button(left, text="Randomize", command=self.randomize).pack(fill="x", pady=(4, 12))
        ttk.Button(left, text="Clear Effects", command=self.clear_effects).pack(fill="x", pady=(0, 12))

        ttk.Label(left, text="Effect Stack").pack(anchor="w")
        self.effect_list = tk.Listbox(left, height=12, exportselection=False)
        self.effect_list.pack(fill="both", expand=True)
        self.effect_list.bind("<<ListboxSelect>>", self.on_effect_select)
        list_buttons = ttk.Frame(left)
        list_buttons.pack(fill="x", pady=4)
        ttk.Button(list_buttons, text="Remove", command=self.remove_effect).pack(side="left", padx=2)
        ttk.Button(list_buttons, text="Up", command=lambda: self.move_effect(-1)).pack(side="left", padx=2)
        ttk.Button(list_buttons, text="Down", command=lambda: self.move_effect(1)).pack(side="left", padx=2)

        ttk.Label(left, text="Add Effect").pack(anchor="w", pady=(8, 0))
        self.label_to_kind = {spec.label: kind for kind, spec in EFFECT_SPECS.items()}
        self.effect_kind_var.set(next(iter(self.label_to_kind)))
        self.effect_kind_box = ttk.Combobox(
            left,
            textvariable=self.effect_kind_var,
            values=list(self.label_to_kind),
            state="readonly",
        )
        self.effect_kind_box.pack(fill="x", pady=(0, 4))
        ttk.Button(left, text="Add to Stack", command=self.add_effect).pack(fill="x")

        self.preview_label = tk.Label(
            center,
            background="#111111",
            foreground="white",
            anchor="center",
            text="Open an image or video to begin.",
        )
        self.preview_label.pack(fill="both", expand=True)

        self.params_title = ttk.Label(right, text="Effect Parameters", font=("TkDefaultFont", 11, "bold"))
        self.params_title.pack(anchor="w")
        self.params_frame = ttk.Frame(right)
        self.params_frame.pack(fill="both", expand=True, pady=(8, 0))

        status = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w", padding=4)
        status.grid(row=2, column=0, columnspan=3, sticky="ew")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def open_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Open image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")],
        )
        if not path:
            return
        try:
            media = load_image(path)
        except Exception as exc:
            messagebox.showerror("Could not open image", str(exc), parent=self.root)
            return
        self.stop_playback()
        self.media = media
        self.current_frame = 0
        self.effects = []
        self.preset_var.set("Original")
        self.status_var.set(f"Loaded image: {Path(path).name}")
        self.refresh_all()

    def open_video(self) -> None:
        path = filedialog.askopenfilename(
            title="Open video",
            filetypes=[("Videos", "*.mp4 *.mov *.mkv *.webm *.avi *.m4v")],
        )
        if not path:
            return
        self.status_var.set("Loading video...")
        self.root.update_idletasks()
        try:
            media = load_video(path)
        except Exception as exc:
            self.status_var.set("Could not load video.")
            messagebox.showerror("Could not open video", str(exc), parent=self.root)
            return
        self.stop_playback()
        self.media = media
        self.current_frame = 0
        self.effects = []
        self.preset_var.set("Original")
        self.status_var.set(f"Loaded video: {Path(path).name} ({len(media.frames)} preview frames)")
        self.refresh_all()
        self.start_playback()

    def apply_preset(self) -> None:
        self.effects = preset_effects(self.preset_var.get())
        self.selected_index = 0 if self.effects else None
        self.refresh_all()

    def randomize(self) -> None:
        self.effects = random_effects()
        self.preset_var.set("Original")
        self.selected_index = 0 if self.effects else None
        self.status_var.set("Random effects applied.")
        self.refresh_all()

    def clear_effects(self) -> None:
        self.effects = []
        self.selected_index = None
        self.preset_var.set("Original")
        self.refresh_all()

    def add_effect(self) -> None:
        kind = self.label_to_kind[self.effect_kind_var.get()]
        self.effects.append(create_effect(kind))
        self.selected_index = len(self.effects) - 1
        self.refresh_all()

    def remove_effect(self) -> None:
        index = self.selected_index
        if index is None:
            return
        del self.effects[index]
        self.selected_index = min(index, len(self.effects) - 1) if self.effects else None
        self.refresh_all()

    def move_effect(self, direction: int) -> None:
        index = self.selected_index
        if index is None:
            return
        destination = index + direction
        if not 0 <= destination < len(self.effects):
            return
        self.effects[index], self.effects[destination] = self.effects[destination], self.effects[index]
        self.selected_index = destination
        self.refresh_all()

    def on_effect_select(self, _event: tk.Event | None = None) -> None:
        selection = self.effect_list.curselection()
        self.selected_index = selection[0] if selection else None
        self.build_parameter_controls()

    def selected_effect(self) -> Effect | None:
        if self.selected_index is None or not 0 <= self.selected_index < len(self.effects):
            return None
        return self.effects[self.selected_index]

    def refresh_effect_list(self) -> None:
        self.effect_list.delete(0, tk.END)
        for index, effect in enumerate(self.effects, start=1):
            self.effect_list.insert(tk.END, f"{index}. {EFFECT_SPECS[effect.kind].label}")
        if self.effects:
            index = self.selected_index if self.selected_index is not None else len(self.effects) - 1
            index = max(0, min(index, len(self.effects) - 1))
            self.selected_index = index
            self.effect_list.selection_set(index)
            self.effect_list.see(index)
        else:
            self.selected_index = None
        self.build_parameter_controls()

    def build_parameter_controls(self) -> None:
        for child in self.params_frame.winfo_children():
            child.destroy()
        effect = self.selected_effect()
        if effect is None:
            ttk.Label(self.params_frame, text="Select an effect to adjust its parameters.").pack(anchor="w")
            return
        spec = EFFECT_SPECS[effect.kind]
        self.params_title.config(text=spec.label)
        for name, parameter in spec.parameters.items():
            row = ttk.Frame(self.params_frame)
            row.pack(fill="x", pady=5)
            ttk.Label(row, text=parameter.label).pack(anchor="w")
            scale = tk.Scale(
                row,
                from_=parameter.minimum,
                to=parameter.maximum,
                resolution=parameter.step,
                orient="horizontal",
                showvalue=True,
                command=lambda value, e=effect, n=name: self.update_parameter(e, n, float(value)),
            )
            scale.set(effect.params[name])
            scale.pack(fill="x")

    def update_parameter(self, effect: Effect, name: str, value: float) -> None:
        effect.params[name] = value
        self.schedule_preview()

    def refresh_all(self) -> None:
        self.refresh_effect_list()
        self.render_preview()

    def schedule_preview(self) -> None:
        if self._preview_after is not None:
            self.root.after_cancel(self._preview_after)
        self._preview_after = self.root.after(60, self.render_preview)

    def render_preview(self) -> None:
        self._preview_after = None
        if self.media is None:
            self.show_placeholder()
            return
        index = min(self.current_frame, len(self.media.frames) - 1)
        frame = self.media.frames[index]
        previous = None
        if self.media.kind == "video" and index > 0:
            previous = self.media.frames[index - 1]
        result = apply_effects(frame, self.effects, frame_index=index, previous_frame=previous)
        self.show_image(result)

    def show_placeholder(self) -> None:
        self._photo = None
        self.preview_label.configure(image="", text="Open an image or video to begin.")

    def show_image(self, image: Image.Image) -> None:
        width = max(self.preview_label.winfo_width(), 320)
        height = max(self.preview_label.winfo_height(), 240)
        preview = image.copy()
        preview.thumbnail((width, height), Image.Resampling.LANCZOS)
        self._photo = ImageTk.PhotoImage(preview)
        self.preview_label.configure(image=self._photo, text="")

    def toggle_playback(self) -> None:
        if self.media is None or self.media.kind != "video":
            self.status_var.set("Open a video to use playback.")
            return
        if self.playing:
            self.stop_playback()
        else:
            self.start_playback()

    def start_playback(self) -> None:
        if self.media is None or self.media.kind != "video":
            return
        self.stop_playback()
        self.playing = True
        self.play_button.config(text="Pause")
        self.schedule_next_frame()

    def stop_playback(self) -> None:
        self.playing = False
        if self._play_after is not None:
            self.root.after_cancel(self._play_after)
            self._play_after = None
        if hasattr(self, "play_button"):
            self.play_button.config(text="Play")

    def schedule_next_frame(self) -> None:
        if self.media is None or not self.playing:
            return
        delay = max(20, round(1000 / max(self.media.fps, 1)))
        self._play_after = self.root.after(delay, self.advance_frame)

    def advance_frame(self) -> None:
        self._play_after = None
        if not self.playing or self.media is None or self.media.kind != "video":
            return
        self.current_frame = (self.current_frame + 1) % len(self.media.frames)
        self.render_preview()
        self.schedule_next_frame()

    def export(self) -> None:
        if self.media is None:
            messagebox.showinfo("Nothing to export", "Open an image or video first.", parent=self.root)
            return
        default_extension = ".mp4" if self.media.kind == "video" else ".png"
        path = filedialog.asksaveasfilename(
            title="Export media",
            defaultextension=default_extension,
            initialfile=f"photo_studio{default_extension}",
            filetypes=[
                ("PNG image", "*.png"),
                ("JPEG image", "*.jpg"),
                ("GIF animation", "*.gif"),
                ("MP4 video", "*.mp4"),
            ],
        )
        if not path:
            return
        destination = Path(path)
        if not destination.suffix:
            destination = destination.with_suffix(default_extension)
        self.status_var.set("Exporting...")
        self.root.update_idletasks()
        try:
            export_media(self.media, self.effects, destination, current_frame=self.current_frame)
        except Exception as exc:
            self.status_var.set("Export failed.")
            messagebox.showerror("Export failed", str(exc), parent=self.root)
            return
        self.status_var.set(f"Exported: {destination.name}")

    def on_close(self) -> None:
        self.stop_playback()
        if self._preview_after is not None:
            self.root.after_cancel(self._preview_after)
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    PhotoStudioApp(root)
    root.mainloop()
