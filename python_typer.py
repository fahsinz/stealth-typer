"""
Human Auto-Typer Elite — Stealth Edition v1.0
A realistic human-like auto-typing tool with smart formatting,
context-aware typos, window targeting, and live progress tracking.
"""

import customtkinter as ctk
from tkinter import messagebox
import pyautogui
import time
import random
import threading
import platform
import re
import pygetwindow as gw
import string

# tweak these defaults if it feels too robotic or too slow
CONFIG = {
    "error_rate_default": 0.10,
    "delays": {
        "Slow":   (0.35, 0.55),   # ~30 wpm
        "Normal": (0.18, 0.28),   # ~55 wpm
        "Fast":   (0.11, 0.15),   # ~75 wpm
    },
    "sentence_pause": {
        "Slow":   (0.8, 1.4),
        "Normal": (0.5, 0.9),
        "Fast":   (0.25, 0.45),
    },
    "typo_realization_pause": (0.15, 0.35),
    "typo_correction_pause": (0.08, 0.18),
    "focus_check_interval": 50,  # check if we still have focus every 50 chars so we don't type into the void
    "window_switch_buffer": 1.5,
}

# map of keys to their physical keyboard neighbors to generate realistic fat-finger mistakes
NEIGHBOR_KEYS: dict[str, str] = {
    'a': 'sqwz', 'b': 'vghn', 'c': 'xdfv', 'd': 'sfecx', 'e': 'wrsdf',
    'f': 'dgrtcv', 'g': 'fhtyvb', 'h': 'gjuybn', 'i': 'ujkol', 'j': 'hkunm',
    'k': 'jlimo', 'l': 'kop', 'm': 'njk', 'n': 'bhjm', 'o': 'iklp',
    'p': 'ol', 'q': 'wa', 'r': 'edft', 's': 'adwxze', 't': 'rfgy',
    'u': 'yhjik', 'v': 'cfgb', 'w': 'qase', 'x': 'zsdc', 'y': 'tghu',
    'z': 'xas',
}

# global pyautogui setup
pyautogui.PAUSE = 0.01
pyautogui.FAILSAFE = True

# handle mac vs windows modifiers
IS_MAC = platform.system() == "Darwin"
MOD = "command" if IS_MAC else "ctrl"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# app color palette
C = {
    "bg_dark":      "#0d0f12",
    "bg_card":      "#161a20",
    "bg_sidebar":   "#10131a",
    "bg_input":     "#1c2028",
    "border":       "#2a2f3a",
    "accent":       "#6c5ce7",
    "accent_hover": "#7f70f0",
    "success":      "#00cec9",
    "danger":       "#ff6b6b",
    "danger_hover": "#ff8787",
    "text":         "#e2e8f0",
    "text_dim":     "#6b7280",
    "text_muted":   "#4a5568",
    "highlight":    "#a78bfa",
}


class StealthTyper(ctk.CTk):
    """Main GUI app class"""

    def __init__(self) -> None:
        super().__init__()

        self.title("Stealth Typer — v2.0")
        self.geometry("1080x780")
        self.minsize(850, 620)
        self.configure(fg_color=C["bg_dark"])

        # app state tracking
        self.is_running: bool = False
        self.is_paused: bool = False
        self.resume_index: int = 0
        self.target_window_title: str | None = None
        self.error_rate: float = CONFIG["error_rate_default"]
        self.appearance_mode: str = "dark"

        # main layout grid setup
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()
        self._build_status_bar()

    # --- UI SETUP ---

    def _build_sidebar(self) -> None:
        """Sets up the left sidebar panel"""
        self.sidebar = ctk.CTkFrame(self, width=290, corner_radius=0, fg_color=C["bg_sidebar"],
                                     border_width=0)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # logo / title
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=24, pady=(28, 4))

        ctk.CTkLabel(logo_frame, text="◈", font=ctk.CTkFont(size=28),
                     text_color=C["accent"]).pack(side="left", padx=(0, 10))
        title_frame = ctk.CTkFrame(logo_frame, fg_color="transparent")
        title_frame.pack(side="left")
        ctk.CTkLabel(title_frame, text="STEALTH TYPER",
                     font=ctk.CTkFont(family="Consolas", size=17, weight="bold"),
                     text_color=C["text"]).pack(anchor="w")
        ctk.CTkLabel(title_frame, text="v2.0  ·  Human Emulation",
                     font=ctk.CTkFont(size=11), text_color=C["text_dim"]).pack(anchor="w")

        self._divider()

        # window selection dropdown
        self._section_label("TARGET WINDOW")

        self.window_list = ctk.CTkComboBox(
            self.sidebar, values=["Click refresh to scan..."], width=242,
            fg_color=C["bg_input"], border_color=C["border"],
            button_color=C["accent"], button_hover_color=C["accent_hover"],
            dropdown_fg_color=C["bg_card"], dropdown_hover_color=C["accent"],
            font=ctk.CTkFont(size=12), corner_radius=8,
        )
        self.window_list.pack(padx=24, pady=(0, 8))

        ctk.CTkButton(
            self.sidebar, text="⟳  Refresh Windows", fg_color=C["bg_input"],
            hover_color=C["border"], text_color=C["text_dim"],
            font=ctk.CTkFont(size=12), height=32, corner_radius=8,
            border_width=1, border_color=C["border"],
            command=self.refresh_windows
        ).pack(padx=24)

        self._divider()

        # typo chance slider
        self._section_label("TYPO RATE")

        self.error_label = ctk.CTkLabel(
            self.sidebar, text=f"{int(self.error_rate * 100)}%",
            font=ctk.CTkFont(family="Consolas", size=22, weight="bold"),
            text_color=C["highlight"]
        )
        self.error_label.pack(padx=24, pady=(0, 4))

        self.error_slider = ctk.CTkSlider(
            self.sidebar, from_=0, to=0.30, number_of_steps=30,
            command=self._on_error_slider,
            fg_color=C["border"], progress_color=C["accent"],
            button_color=C["highlight"], button_hover_color=C["accent_hover"],
            width=242
        )
        self.error_slider.set(self.error_rate)
        self.error_slider.pack(padx=24, pady=(0, 2))

        slider_labels = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        slider_labels.pack(fill="x", padx=28)
        ctk.CTkLabel(slider_labels, text="0%", font=ctk.CTkFont(size=10),
                     text_color=C["text_muted"]).pack(side="left")
        ctk.CTkLabel(slider_labels, text="30%", font=ctk.CTkFont(size=10),
                     text_color=C["text_muted"]).pack(side="right")

        self._divider()

        # dark/light mode toggle
        self._section_label("APPEARANCE")
        self.theme_btn = ctk.CTkButton(
            self.sidebar, text="☀  Switch to Light", fg_color=C["bg_input"],
            hover_color=C["border"], text_color=C["text_dim"],
            font=ctk.CTkFont(size=12), height=32, corner_radius=8,
            border_width=1, border_color=C["border"],
            command=self._toggle_theme
        )
        self.theme_btn.pack(padx=24)

        self._divider()

        # quick reference for format tags
        self._section_label("FORMAT TAGS")
        tags_text = (
            "[B]…[/B]  Bold\n"
            "[I]…[/I]  Italic\n"
            "[U]…[/U]  Underline\n"
            "[H1]…    Heading 1  (Docs)\n"
            "[H2]…    Heading 2  (Docs)\n"
            "[BULLET]  Bullet point"
        )
        ctk.CTkLabel(self.sidebar, text=tags_text, justify="left",
                     font=ctk.CTkFont(family="Consolas", size=11),
                     text_color=C["text_dim"]).pack(padx=28, anchor="w")

        # hotkey footer pushed to the bottom
        spacer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        hotkey_frame = ctk.CTkFrame(self.sidebar, fg_color=C["bg_input"], corner_radius=8)
        hotkey_frame.pack(padx=24, pady=(0, 24), fill="x")
        ctk.CTkLabel(hotkey_frame, text="⌨  F6 — Start / Stop globally",
                     font=ctk.CTkFont(size=11), text_color=C["text_dim"]).pack(pady=10)

    def _build_main(self) -> None:
        """Sets up the main text area and controls"""
        self.main_frame = ctk.CTkFrame(self, corner_radius=16, fg_color=C["bg_card"],
                                        border_width=1, border_color=C["border"])
        self.main_frame.grid(row=0, column=1, padx=(0, 24), pady=20, sticky="nsew")

        # top header
        header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 0))

        ctk.CTkLabel(header, text="Document Input",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=C["text"]).pack(side="left")

        # stats and paste button
        right_header = ctk.CTkFrame(header, fg_color="transparent")
        right_header.pack(side="right")

        self.char_count_label = ctk.CTkLabel(
            right_header, text="0 chars  ·  0 words",
            font=ctk.CTkFont(family="Consolas", size=11), text_color=C["text_muted"]
        )
        self.char_count_label.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            right_header, text="📋 Paste", width=80, height=28,
            fg_color=C["bg_input"], hover_color=C["border"],
            text_color=C["text_dim"], font=ctk.CTkFont(size=11),
            corner_radius=6, border_width=1, border_color=C["border"],
            command=self._paste_clipboard
        ).pack(side="left")

        # main text box
        display_font = ("Consolas", 14) if platform.system() == "Windows" else ("Menlo", 14)

        self.text_area = ctk.CTkTextbox(
            self.main_frame, font=display_font, corner_radius=10,
            border_width=1, border_color=C["border"],
            fg_color=C["bg_input"], text_color=C["text"],
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["text_muted"],
        )
        self.text_area.pack(fill="both", expand=True, padx=24, pady=(12, 16))
        self.text_area.bind("<KeyRelease>", lambda e: self._update_char_count())

        # speed and eta controls
        controls = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        controls.pack(fill="x", padx=24)

        # speed radio buttons
        speed_group = ctk.CTkFrame(controls, fg_color="transparent")
        speed_group.pack(side="left")

        ctk.CTkLabel(speed_group, text="SPEED", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=C["text_muted"]).pack(anchor="w", pady=(0, 4))

        self.speed_var = ctk.StringVar(value="Normal")
        self.speed_menu = ctk.CTkSegmentedButton(
            speed_group, values=["Slow", "Normal", "Fast"],
            variable=self.speed_var,
            font=ctk.CTkFont(size=12),
            fg_color=C["bg_input"], selected_color=C["accent"],
            selected_hover_color=C["accent_hover"],
            unselected_color=C["bg_input"],
            unselected_hover_color=C["border"],
            corner_radius=8,
        )
        self.speed_menu.pack()

        # eta and reset logic
        right_controls = ctk.CTkFrame(controls, fg_color="transparent")
        right_controls.pack(side="right")

        self.eta_label = ctk.CTkLabel(
            right_controls, text="",
            font=ctk.CTkFont(family="Consolas", size=11), text_color=C["text_muted"]
        )
        self.eta_label.pack(side="left", padx=(0, 16))

        ctk.CTkButton(
            right_controls, text="↺  Reset Progress", width=140, height=32,
            fg_color="transparent", hover_color=C["border"],
            text_color=C["text_dim"], font=ctk.CTkFont(size=12),
            corner_radius=8, border_width=1, border_color=C["border"],
            command=self.reset_progress
        ).pack(side="left")

        # big start/stop buttons
        btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=24, pady=(16, 20))

        self.start_btn = ctk.CTkButton(
            btn_frame, text="▶  START / RESUME",
            fg_color=C["accent"], hover_color=C["accent_hover"],
            font=ctk.CTkFont(size=14, weight="bold"), height=52,
            corner_radius=10, command=self.start_thread
        )
        self.start_btn.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.stop_btn = ctk.CTkButton(
            btn_frame, text="■  STOP",
            fg_color=C["danger"], hover_color=C["danger_hover"],
            font=ctk.CTkFont(size=14, weight="bold"), height=52,
            corner_radius=10, state="disabled", command=self.stop
        )
        self.stop_btn.pack(side="left", fill="x", expand=True)

    def _build_status_bar(self) -> None:
        """Bottom status bar setup"""
        self.status_bar = ctk.CTkFrame(self, height=44, corner_radius=0,
                                        fg_color=C["bg_sidebar"], border_width=0)
        self.status_bar.grid(row=1, column=1, sticky="ew", padx=(0, 24))

        inner = ctk.CTkFrame(self.status_bar, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=8)

        self.status_dot = ctk.CTkLabel(inner, text="●", font=ctk.CTkFont(size=10),
                                        text_color=C["text_muted"])
        self.status_dot.pack(side="left", padx=(0, 8))

        self.status_label = ctk.CTkLabel(
            inner, text="Ready — select a window and paste your text",
            font=ctk.CTkFont(size=12), text_color=C["text_dim"]
        )
        self.status_label.pack(side="left")

        self.progress_label = ctk.CTkLabel(
            inner, text="",
            font=ctk.CTkFont(family="Consolas", size=11), text_color=C["text_muted"]
        )
        self.progress_label.pack(side="right")

    # --- HELPERS ---

    def _section_label(self, text: str) -> None:
        """Helper for sidebar section headers"""
        ctk.CTkLabel(self.sidebar, text=text,
                     font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=C["text_muted"]).pack(padx=28, pady=(0, 8), anchor="w")

    def _divider(self) -> None:
        """Draws a subtle line"""
        d = ctk.CTkFrame(self.sidebar, height=1, fg_color=C["border"])
        d.pack(fill="x", padx=24, pady=16)

    def _on_error_slider(self, value: float) -> None:
        """Update error rate state"""
        self.error_rate = round(value, 2)
        self.error_label.configure(text=f"{int(self.error_rate * 100)}%")

    def _toggle_theme(self) -> None:
        """Flips the appearance mode"""
        if self.appearance_mode == "dark":
            ctk.set_appearance_mode("light")
            self.appearance_mode = "light"
            self.theme_btn.configure(text="🌙  Switch to Dark")
        else:
            ctk.set_appearance_mode("dark")
            self.appearance_mode = "dark"
            self.theme_btn.configure(text="☀  Switch to Light")

    def _paste_clipboard(self) -> None:
        """Dump clipboard into the text box"""
        try:
            text = self.clipboard_get()
            self.text_area.insert("end", text)
            self._update_char_count()
        except Exception:
            self.status_label.configure(text="Clipboard is empty or unreadable.")

    def _update_char_count(self) -> None:
        """Recalc chars and words"""
        raw = self.text_area.get("1.0", "end-1c")
        chars = len(raw)
        words = len(raw.split()) if raw.strip() else 0
        self.char_count_label.configure(text=f"{chars:,} chars  ·  {words:,} words")
        self._update_eta(chars)

    def _update_eta(self, total_chars: int = 0) -> None:
        """Guess how long it'll take based on current speed"""
        if total_chars == 0:
            raw = self.text_area.get("1.0", "end-1c")
            total_chars = len(raw)

        remaining = max(0, total_chars - self.resume_index)
        speed = self.speed_var.get()
        avg_delay = sum(CONFIG["delays"][speed]) / 2
        seconds = remaining * avg_delay
        if seconds < 60:
            eta_text = f"~{int(seconds)}s"
        else:
            m, s = divmod(int(seconds), 60)
            eta_text = f"~{m}m {s}s"
        self.eta_label.configure(text=f"ETA: {eta_text}")

    def _set_status(self, text: str, color: str = "dim") -> None:
        """Update the status text and color dot"""
        color_map = {
            "dim": C["text_dim"],
            "active": C["success"],
            "warn": C["danger"],
            "accent": C["accent"],
        }
        c = color_map.get(color, color)
        self.status_label.configure(text=text, text_color=c)
        self.status_dot.configure(text_color=c)

    # --- WINDOW STUFF ---

    def refresh_windows(self) -> None:
        """Grab all active windows and dump them in the dropdown"""
        try:
            titles = sorted(set(w.title for w in gw.getAllWindows() if w.title.strip()))
            if titles:
                self.window_list.configure(values=titles)
                self._set_status(f"Found {len(titles)} windows.")
            else:
                self._set_status("No windows found.", "warn")
        except Exception as e:
            self._set_status(f"Window scan failed: {e}", "warn")

    def _activate_target(self) -> bool:
        """Try to focus the selected window. Returns True if it worked."""
        try:
            wins = gw.getWindowsWithTitle(self.target_window_title)
            if not wins:
                self._set_status(f"Window not found: {self.target_window_title}", "warn")
                return False
            wins[0].activate()
            time.sleep(CONFIG["window_switch_buffer"])
            return True
        except Exception as e:
            self._set_status(f"Could not activate window: {e}", "warn")
            return False

    def _is_target_focused(self) -> bool:
        """Make sure our target window is still the active one"""
        try:
            active = gw.getActiveWindow()
            if active and self.target_window_title:
                return self.target_window_title in active.title
        except Exception:
            pass
        return False

    # --- CORE TYPING ENGINE ---

    def _simulate_typo(self, intended_char: str) -> None:
        """Fat-finger a key, panic for a sec, then backspace it"""
        lower = intended_char.lower()
        neighbors = NEIGHBOR_KEYS.get(lower, "")
        wrong = random.choice(neighbors) if neighbors else random.choice(string.ascii_lowercase)
        # keep the casing the same if they meant to type a capital letter
        if intended_char.isupper():
            wrong = wrong.upper()

        pyautogui.write(wrong, interval=0)
        time.sleep(random.uniform(*CONFIG["typo_realization_pause"]))
        pyautogui.press('backspace')
        time.sleep(random.uniform(*CONFIG["typo_correction_pause"]))

    def _type_char(self, char: str) -> None:
        """Types a single char. Handles weird unicode stuff too."""
        if char == "\n":
            pyautogui.press('enter')
        elif char == "\t":
            pyautogui.press('tab')
        elif ord(char) > 127:
            # pyautogui hates unicode, so we copy-paste it instead
            try:
                import pyperclip
                pyperclip.copy(char)
                pyautogui.hotkey(MOD, 'v')
                time.sleep(0.05)
            except ImportError:
                pyautogui.write(char, interval=0)
        else:
            pyautogui.write(char, interval=0)

    def _handle_format_tag(self, tag: str) -> None:
        """Fires keyboard shortcuts for stuff like [B] or [H1]"""
        tag_upper = tag.upper()
        shortcuts = {
            "B": (MOD, 'b'), "/B": (MOD, 'b'),
            "I": (MOD, 'i'), "/I": (MOD, 'i'),
            "U": (MOD, 'u'), "/U": (MOD, 'u'),
        }
        if tag_upper in shortcuts:
            pyautogui.hotkey(*shortcuts[tag_upper])
        elif tag_upper == "H1":
            pyautogui.hotkey(MOD, 'alt', '1')
        elif tag_upper == "H2":
            pyautogui.hotkey(MOD, 'alt', '2')
        elif tag_upper == "BULLET":
            pyautogui.hotkey(MOD, 'shift', '8')

    def _typing_loop(self, raw: str) -> None:
        """The actual typing logic. Loops through the text and simulates keypresses."""
        delays = CONFIG["delays"][self.speed_var.get()]
        sentence_pause = CONFIG["sentence_pause"][self.speed_var.get()]
        total = len(raw)

        while self.resume_index < total and self.is_running:
            # bail if they clicked away from the window
            if self.resume_index % CONFIG["focus_check_interval"] == 0:
                if not self._is_target_focused():
                    self._set_status("Target lost focus — pausing…", "warn")
                    self.is_paused = True
                    while not self._is_target_focused() and self.is_running:
                        time.sleep(0.5)
                    if not self.is_running:
                        break
                    self.is_paused = False
                    self._set_status(f"Resumed at char {self.resume_index:,}…", "active")
                    time.sleep(0.3)

            remaining = raw[self.resume_index:]

            # check if we hit a formatting tag
            tag_match = re.match(r'\[(/?(?:B|I|U|H[12]|BULLET))\]', remaining, re.IGNORECASE)
            if tag_match:
                self._handle_format_tag(tag_match.group(1))
                self.resume_index += len(tag_match.group(0))
                continue

            char = raw[self.resume_index]

            # roll the dice for a typo
            if char.isalpha() and random.random() < self.error_rate:
                self._simulate_typo(char)

            # actually type the thing
            self._type_char(char)
            self.resume_index += 1

            # update UI every 20 chars so it doesn't lag
            if self.resume_index % 20 == 0 or self.resume_index == total:
                pct = int(self.resume_index / total * 100)
                self.progress_label.configure(text=f"{self.resume_index:,} / {total:,}  ({pct}%)")

            # sleep for a bit to seem human
            time.sleep(random.uniform(*delays))
            if char in ".!?":
                time.sleep(random.uniform(*sentence_pause))
            elif char == ",":
                time.sleep(random.uniform(0.1, 0.3))

    def run_logic(self) -> None:
        """Entry point for the background typing thread"""
        raw = self.text_area.get("1.0", "end-1c")
        if not raw.strip():
            self._set_status("Nothing to type.", "warn")
            return

        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")

        if not self._activate_target():
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")
            return

        self._set_status(f"Typing from char {self.resume_index:,}…", "active")

        try:
            self._typing_loop(raw)
        except pyautogui.FailSafeException:
            self._set_status("Failsafe triggered (mouse to corner). Stopped.", "warn")
        except Exception as e:
            self._set_status(f"Error: {e}", "warn")

        finished = self.resume_index >= len(raw)
        if finished:
            self._set_status("✓ Document complete.", "accent")
            self.progress_label.configure(text="Done")
        else:
            self._set_status(f"Paused at char {self.resume_index:,}. Press Start to resume.", "dim")

        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")

    # --- BUTTON ACTIONS ---

    def reset_progress(self) -> None:
        """Reset everything back to 0"""
        self.resume_index = 0
        self.progress_label.configure(text="")
        self._set_status("Progress cleared — will start from the top.", "dim")
        self._update_eta()

    def stop(self) -> None:
        """Kill the typing loop"""
        self.is_running = False

    def start_thread(self) -> None:
        """Sanity checks before kicking off the typing thread"""
        target = self.window_list.get()
        if not target or target.startswith("Click refresh"):
            messagebox.showwarning(
                "No Window Selected",
                "Please click 'Refresh Windows' and select your target window first."
            )
            return

        self.target_window_title = target
        self.is_running = True
        self._update_eta()
        threading.Thread(target=self.run_logic, daemon=True).start()

    def _global_hotkey_listener(self) -> None:
        """Background listener for the F6 hotkey"""
        try:
            import keyboard
            keyboard.add_hotkey('F6', self._toggle_via_hotkey)
            keyboard.wait()
        except ImportError:
            pass  # keyboard module missing, just silently ignore
        except Exception:
            pass

    def _toggle_via_hotkey(self) -> None:
        """F6 toggle logic"""
        if self.is_running:
            self.stop()
        else:
            self.start_thread()


if __name__ == "__main__":
    app = StealthTyper()
    # spin up the hotkey listener in a daemon thread
    threading.Thread(target=app._global_hotkey_listener, daemon=True).start()
    app.mainloop()