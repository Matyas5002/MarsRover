import json
import os
import shutil
import subprocess
import sys
import time
from typing import Callable, List, Mapping, Optional, TextIO, Tuple

ENTER_ALT_SCREEN = "\033[?1049h"
EXIT_ALT_SCREEN = "\033[?1049l"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
CLEAR_LINE = "\033[K"


def _default_terminal_size() -> Tuple[int, int]:
    size = shutil.get_terminal_size(fallback=(80, 24))
    return (size.columns, size.lines)


class KittyFontScaler:
    """Optional Kitty terminal font scaling via `kitten @ set-font-size`."""

    def __init__(
        self,
        target_font_size: Optional[float] = None,
        run_fn: Callable[..., subprocess.CompletedProcess] = subprocess.run,
        which_fn: Callable[[str], Optional[str]] = shutil.which,
        get_size_fn: Callable[[], Tuple[int, int]] = _default_terminal_size,
        sleep_fn: Callable[[float], None] = time.sleep,
        env: Optional[Mapping[str, str]] = None,
    ):
        self.target_font_size = target_font_size
        self.run_fn = run_fn
        self.which_fn = which_fn
        self.get_size_fn = get_size_fn
        self.sleep_fn = sleep_fn
        self.env = env if env is not None else os.environ
        self.original_font_size: Optional[float] = None
        self.terminal_size: Tuple[int, int] = self.get_size_fn()

    def _detect_original_font_size(self) -> Optional[float]:
        if self.target_font_size is None or self.target_font_size <= 0:
            return None
        if not (self.env.get("KITTY_WINDOW_ID") or self.env.get("KITTY_LISTEN_ON")):
            return None
        if not self.which_fn("kitten"):
            return None

        try:
            proc = self.run_fn(
                ["kitten", "@", "ls"],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
        except (OSError, subprocess.SubprocessError):
            return None

        if proc.returncode != 0 or not proc.stdout:
            return None

        try:
            os_windows = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return None

        if not isinstance(os_windows, list) or not os_windows:
            return None

        chosen = None
        for os_win in os_windows:
            for tab in os_win.get("tabs", []):
                if any(win.get("is_self") for win in tab.get("windows", [])):
                    chosen = os_win
                    break
            if chosen is not None:
                break
        if chosen is None:
            chosen = os_windows[0]

        font_size = chosen.get("font_size")
        if isinstance(font_size, (int, float)) and font_size > 0:
            return float(font_size)
        return None

    def _set_font_size(self, size: float) -> bool:
        try:
            proc = self.run_fn(
                ["kitten", "@", "set-font-size", f"{size:g}"],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
            return proc.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def __enter__(self) -> "KittyFontScaler":
        if self.target_font_size is None or self.target_font_size <= 0:
            self.terminal_size = self.get_size_fn()
            return self
        if not (self.env.get("KITTY_WINDOW_ID") or self.env.get("KITTY_LISTEN_ON")):
            self.terminal_size = self.get_size_fn()
            return self
        if not self.which_fn("kitten"):
            self.terminal_size = self.get_size_fn()
            return self

        orig = self._detect_original_font_size()
        prev_size = self.get_size_fn()
        if self._set_font_size(self.target_font_size):
            self.original_font_size = orig if orig is not None else 0.0
            for _ in range(10):
                self.sleep_fn(0.05)
                new_size = self.get_size_fn()
                if new_size != prev_size:
                    break
        self.terminal_size = self.get_size_fn()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        if self.original_font_size is not None:
            self._set_font_size(self.original_font_size)
            self.original_font_size = None
        return False


class TerminalAnimator:
    def __init__(
        self,
        fps,
        stream: Optional[TextIO] = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        get_size_fn: Callable[[], Tuple[int, int]] = _default_terminal_size,
    ):
        if fps <= 0:
            raise ValueError("FPS must be positive.")
        self.fps = fps
        self.frame_delay = 1.0 / fps
        self.stream = stream if stream is not None else sys.stdout
        self.sleep_fn = sleep_fn
        self.get_size_fn = get_size_fn
        self.terminal_size: Tuple[int, int] = self.get_size_fn()
        self._prev_lines: List[str] = []
        self._active = False

    def __enter__(self) -> "TerminalAnimator":
        self.terminal_size = self.get_size_fn()
        self.stream.write(ENTER_ALT_SCREEN + HIDE_CURSOR + CLEAR_SCREEN)
        self.stream.flush()
        self._active = True
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        if self._active:
            self.stream.write(SHOW_CURSOR + EXIT_ALT_SCREEN)
            self.stream.flush()
            self._active = False
        return False

    def draw_initial(self, rendered_grid: str, status_text: str) -> None:
        lines = rendered_grid.splitlines()
        self._prev_lines = list(lines)
        self.stream.write("\033[1;1H")
        for idx, line in enumerate(lines):
            self.stream.write(f"\033[{idx + 1};1H{line}")
        self.stream.write(f"\033[{len(lines) + 2};1H{CLEAR_LINE}{status_text}")
        self.stream.flush()

    def update(self, rendered_grid: str, status_text: str, wait: bool = True) -> None:
        lines = rendered_grid.splitlines()
        if not self._prev_lines:
            self.draw_initial(rendered_grid, status_text)
        else:
            for y, line in enumerate(lines):
                prev_line = self._prev_lines[y] if y < len(self._prev_lines) else ""
                for x, ch in enumerate(line):
                    if x >= len(prev_line) or prev_line[x] != ch:
                        self.stream.write(f"\033[{y + 1};{x + 1}H{ch}")
            self.stream.write(f"\033[{len(lines) + 2};1H{CLEAR_LINE}{status_text}")
            self.stream.flush()
            self._prev_lines = list(lines)

        if wait:
            self.sleep_fn(self.frame_delay)
