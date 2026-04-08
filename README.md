# Stealth Typer v2.0

A desktop auto-typing tool that simulates realistic human keystrokes — complete with fat-finger typos, natural pauses, and smart formatting. Built with Python and CustomTkinter.

## What It Does

Paste your text into the app, point it at any window (Google Docs, Notepad, a browser input, etc.), and it types it out character by character with human-like timing. It's not copy-paste — every keystroke is individually simulated.

## Features

- **Three speed modes** — Slow (~30 WPM), Normal (~55 WPM), Fast (~75 WPM)
- **Context-aware typos** — mistakes hit neighboring keys on a QWERTY layout, then get corrected with a realistic pause
- **Adjustable error rate** — slider from 0% to 30%
- **Formatting tags** — `[B]`, `[I]`, `[U]`, `[H1]`, `[H2]`, `[BULLET]` trigger keyboard shortcuts for Google Docs formatting
- **Window targeting** — select your target window from a dropdown; the app auto-focuses it before typing
- **Focus guard** — pauses automatically if the target window loses focus, resumes when it's back
- **Smart resume** — stop anytime, pick up exactly where you left off
- **Live progress** — character count, percentage, and ETA update in real time
- **Global hotkey** — F6 to start/stop without switching windows
- **Dark / Light theme** — toggle in the sidebar
- **Unicode support** — special characters get clipboard-pasted instead of typed (requires `pyperclip`)
- **Failsafe recovery** — move your mouse to any screen corner to emergency-stop (pyautogui failsafe)

## Installation

**Requires Python 3.10+** (for `str | None` syntax)

```bash
git clone https://github.com/YOUR_USERNAME/stealth-typer.git
cd stealth-typer
pip install -r requirements.txt
```

> **Note:** The `keyboard` module requires root/admin privileges on some systems for global hotkey listening. If F6 doesn't work, try running with elevated permissions. The app works fine without it — you just won't have the global hotkey.

## Usage

```bash
python stealth_typer.py
```

1. Click **Refresh Windows** to scan for open windows
2. Select your target window from the dropdown
3. Paste or type your text into the input area
4. Pick a speed
5. Hit **Start / Resume**

### Format Tags

Wrap text in tags to trigger keyboard shortcuts while typing:

| Tag | Action |
|-----|--------|
| `[B]...[/B]` | Toggle bold (Ctrl+B) |
| `[I]...[/I]` | Toggle italic (Ctrl+I) |
| `[U]...[/U]` | Toggle underline (Ctrl+U) |
| `[H1]` | Apply Heading 1 (Ctrl+Alt+1) |
| `[H2]` | Apply Heading 2 (Ctrl+Alt+2) |
| `[BULLET]` | Insert bullet point (Ctrl+Shift+8) |

Tags are consumed during typing and won't appear in the output.

## Platform Support

- **Windows** — fully supported
- **macOS** — partially supported (modifier keys adapt automatically, but `pygetwindow` has limited functionality)
- **Linux** — untested, may require additional dependencies for window management

## Dependencies

| Package | Purpose |
|---------|---------|
| `customtkinter` | Modern themed GUI |
| `pyautogui` | Keystroke simulation |
| `PyGetWindow` | Window detection and activation |
| `pyperclip` | Clipboard access for unicode characters |
| `keyboard` | Global hotkey listener (optional) |