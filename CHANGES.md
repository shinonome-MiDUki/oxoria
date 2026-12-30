# Changes from OXORIA

OXORIA-NUBIUM is based on OXORIA 2026.1.9 (commit `0c48408`).

## 0.1.0

### Added
- Undo and redo on the canvas, `Ctrl+S` and the `Delete` key
- Rotate, flip, align and distribute
- Editing and deleting library images, tags with a filter, and categories
- Import of `.oxoarchive` files. Exported archives also keep sizes, rotations, memos and groups
- WebP images
- First setup can copy the library of OXORIA
- **Help → About OXORIA-NUBIUM**
- Image sizes and memos are saved in `.oxoria` files, in a block at the end that OXORIA skips
- A question before unsaved changes are lost: when closing, making a new canvas or opening a file
- **Help → Documentation** opens the manual

### Changed
- Right-clicking selects what is under the mouse, and a new memo appears there
- Menus and buttons without a function are hidden, and actions that need a selection are grayed out without one
- Images are saved in `.oxoria` files at their original resolution
- New name, icon and start-up picture
- Library and settings are stored apart from OXORIA
- New images appear in the library without a restart
- The desktop app contains the license texts and no longer contains unused libraries

### Fixed
- **Recover Color** brings back the image from before processing, also after reopening the file
- Processing an image no longer resets its size or fills transparent areas
- **To Black-White** mixed up red and blue, which made reds too dark and blues too bright
- The empty part of a memo can be clicked and dragged
- Canceling a save no longer clears the canvas
- A damaged file no longer clears the canvas, and a failed save no longer damages the existing file
- Images with the same file name no longer replace each other in the library
- Setting up the app again in an existing folder no longer empties its library
- The screen capture monitor is no longer started again on every launch (Windows)

## Changed files that cannot hold a comment
- `src/oxoria/_resources/assets/icon.png`
- `src/oxoria/_resources/assets/initial_image.jpg`
- `src/oxoria/_resources/init_config/editor_config.json`
- `uv.lock`
