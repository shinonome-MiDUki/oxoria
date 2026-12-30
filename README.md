# Oxoria 🎨

> A modern, open-source reference management tool for creators.

![OXORIA](src/oxoria/_resources/assets/initial_image.jpg)
---

## What is Oxoria?

Oxoria is a feature-rich reference management tool designed for digital artists and 3D creators. Whether you're painting, illustrating, or modelling in 3D, Oxoria helps you collect, organize, and retrieve your visual references — all in one place.

> **Try it now:** `pip install oxoria` → launch with `oxoria`

---

## ✨ Key Features

### 🗂️ Image Grouping
Group images on the canvas to select, move, delete and re-layer them as one. Every group has its own frame, and you can give each one a different color. Groups and their colors are saved in the `.oxoria` file.

### 🔍 Semantic Search
Find references by meaning, not just filename. Type a concept like *"religion"* and Oxoria will surface relevant results such as *"shrine"* — powered by natural language understanding applied to your own image memos.

### 📸 Instant Screenshot Capture
No need to open the app first. With **Oxoria Screen Capture Util** running in the background, press `Cmd+Shift+O` (`Win+Shift+O` on Windows) anytime to capture your screen and import it directly into your reference library.

### 🔁 Duplicate Detection
Oxoria stores a perceptual hash for every image. Re-importing the same image won't create duplicates — your library stays clean automatically.

### 📦 Fully Portable
Your entire reference library lives in a single central repository folder. Copy it to a new machine and pick up exactly where you left off.

### 🐍 Python API
Every UI action and internal operation maps to a Python function. Combine them freely to automate workflows, build custom pipelines, or extend Oxoria however you like. See the [API reference](API_reference.md).

---

## 🖱️ Canvas Controls

| Action | Control |
|---|---|
| Zoom | Mouse wheel (centered on the cursor), or `Ctrl` + `;` / `:` |
| Pan | Drag with the middle mouse button |
| Select several items | Drag a rectangle on the canvas |
| Group | `Ctrl+G`, or right-click → **Group items** |
| Ungroup | `Ctrl+Shift+G`, or right-click → **Ungroup items** |
| Change group frame color | Select a group and press `C` |
| Undo / Redo | `Ctrl+Z` / `Ctrl+Y` or `Ctrl+Shift+Z` |
| Save | `Ctrl+S` |
| Delete | `Delete` |
| Rotate right / left 90° | `Ctrl+R` / `Ctrl+Shift+R`, or **Rotate by angle...** in the menu |
| Flip horizontal / vertical | `Ctrl+H` / `Ctrl+Shift+H` |
| Align / Distribute | Select several items, then right-click → **Align** |
| Edit or delete a library image | Right-click it in **My Resources** |
| Export / import a canvas | **File → Export archive / Import archive** (`.oxoarchive`) |

On macOS, use `⌘` in place of `Ctrl`.

- To resize an image or edit a memo that belongs to a group, ungroup it first.
- Grouping several groups together merges them into one group.
- Menu entries added in newer versions appear even if they are not in your `config/editor_config.json`.
- Undo covers the canvas only. Changes to the library cannot be undone, but deleted image files go to the recycle bin.

---

## 🏗️ Building the Desktop App

Run this on the OS you want to build for (macOS or Windows). The app is written to `dist/`.

```bash
python -m pip install . pyinstaller
python scripts/build.py
```

GitHub Actions also builds macOS (arm64) and Windows (x64) packages, either on a manual run or when a tag starting with `v` is pushed.

---

## 🛠️ Tech Stack

| Category | Details |
|---|---|
| Language | Python 3.13 |
| GUI | PySide6 |
| ML / Search | `tokenizers`, `faiss-cpu`, `onnxruntime`, `huggingface-hub` |
| Image Processing | `Pillow`, `ImageHash`, `opencv-python` |
| Utilities | `numpy`, `psutil`, `setproctitle`, `pynput`, `python-dotenv` |

---

## 🗺️ Roadmap

- [ ] **3D Object Import** — Import `.obj` and other 3D formats as interactive references via OpenGL
- [ ] **Canvas Version Control** — Git-backed versioning of canvas layouts using PyGit
- [ ] **Window Overlay Mode** — Keep references on top with an adjustable transparent window while working in other apps
- [ ] **Partial C++ Migration** — Performance-critical modules (e.g. 3D rendering) migrated to C++ as needed

---

## ⚠️ Known Limitations

- **Image size is not saved** — Resized images return to their initial size when a `.oxoria` file is reopened.
- **Memos are not saved** — Memos on the canvas are not written to `.oxoria` files.
- **Duplicate sensitivity** — The current 16-bit dHash may flag near-identical images (e.g. expression variants) as duplicates. Upgrading to 32-bit dHash is planned.
- **API coherence** — The Python API is functional but spread across modules. A cleaner, more unified interface is in progress.
- **Test coverage** — Automated unit and regression tests are not yet in place; this is a known priority.

---

## 📄 License

Licensed under the **Apache 2.0 License** — free to use, modify, and redistribute for both personal and commercial purposes.

---

## 🔗 Links

- 📁 [GitHub Repository](https://github.com/shinonome-MiDUki/oxoria)
- 📦 [PyPI Package](https://pypi.org/project/oxoria/)

---

*Oxoria is still under active development. Feedback and contributions are very welcome!*
*A stable build is planned for release on Steam once the core feature set is complete.*