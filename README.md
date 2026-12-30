<!-- Modified for OXORIA-NUBIUM, 2026. See CHANGES.md. -->
# OXORIA-NUBIUM

> A reference board for artists: collect images, find them by meaning, and arrange them freely.

**This is an unofficial modified version of [OXORIA](https://github.com/shinonome-MiDUki/oxoria) by shinonome-MiDUki.** It is not made or supported by the author of OXORIA. Please report problems with this version here, not to the original project.

*Nubium* is Latin for "of the clouds". The name stands for arranging references as freely as drifting clouds.

---

## What is different from OXORIA?

- Undo and redo, rotate, flip, align and distribute on the canvas
- Edit, delete, tag and categorize the images in your library
- Export a canvas with its images to one file, and import it again
- WebP images

See [CHANGES.md](CHANGES.md) for the full list.

A manual in Japanese is included with the app: [docs](docs).

### Using it together with OXORIA

Both apps can be installed side by side. OXORIA-NUBIUM keeps its library and settings in its own folder. If OXORIA is already set up on your computer, the first setup offers to **copy** its images and settings. The originals are not changed. `.oxoria` canvas files can be opened in both apps.

---

## ✨ Key Features

### 🗂️ Image Grouping
Group images on the canvas to select, move, delete and re-layer them as one. Every group has its own frame, and you can give each one a different color. Groups and their colors are saved in the `.oxoria` file.

### 🔍 Semantic Search
Find references by meaning, not just filename. Type a concept like *"religion"* and OXORIA-NUBIUM will surface relevant results such as *"shrine"* — powered by natural language understanding applied to your own image memos.

### 📸 Instant Screenshot Capture
No need to open the app first. With the **screen capture monitor** running in the background, press `Cmd+Shift+O` (`Win+Shift+O` on Windows) anytime to capture your screen and import it directly into your reference library.

### 🔁 Duplicate Detection
The app stores a perceptual hash for every image. Re-importing the same image won't create duplicates — your library stays clean automatically.

### 📦 Fully Portable
Your entire reference library lives in a single central repository folder. Copy it to a new machine and pick up exactly where you left off.

### 🐍 Python API
Every UI action and internal operation maps to a Python function. Combine them freely to automate workflows, build custom pipelines, or extend the app however you like. See the [API reference](API_reference.md).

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

Run this on the OS you want to build for (macOS or Windows). The app and its license files are written to `dist/`.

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

## ⚠️ Known Limitations

- **Image size is not saved** — Resized images return to their initial size when a `.oxoria` file is reopened. Archives (`.oxoarchive`) keep it.
- **Memos are not saved** — Memos on the canvas are not written to `.oxoria` files. Archives (`.oxoarchive`) keep them.
- **Duplicate sensitivity** — The current 16-bit dHash may flag near-identical images (e.g. expression variants) as duplicates. Upgrading to 32-bit dHash is planned.
- **API coherence** — The Python API is functional but spread across modules. A cleaner, more unified interface is in progress.
- **Test coverage** — Automated unit and regression tests are not yet in place; this is a known priority.

---

## 📄 License

Licensed under the [Apache License 2.0](LICENSE), like OXORIA itself. [NOTICE](NOTICE) names the original work and the libraries used in the desktop app.
