"""Reusable touch-friendly Tkinter widgets."""
from __future__ import annotations

import tkinter as tk

from . import theme


class TouchButton(tk.Button):
    """Flat button sized for fingers rather than a mouse pointer."""

    def __init__(self, master, text="", command=None, bg=theme.SURFACE,
                 fg=theme.TEXT, font=None, active=None, wraplength=0, **kw):
        kw.setdefault("relief", "flat")
        kw.setdefault("bd", 0)
        kw.setdefault("highlightthickness", 0)
        kw.setdefault("padx", 6)
        kw.setdefault("pady", 6)
        kw.setdefault("cursor", "hand2")
        kw.setdefault("takefocus", 0)
        super().__init__(
            master,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active or _shade(bg),
            activeforeground=fg,
            disabledforeground=theme.MUTED,
            font=font,
            wraplength=wraplength,
            justify="center",
            **kw,
        )
        self._bg = bg

    def set_bg(self, color: str) -> None:
        self._bg = color
        self.configure(bg=color, activebackground=_shade(color))


def _shade(hex_color: str, factor: float = 0.88) -> str:
    """Slightly darker variant of a hex colour, for the pressed state."""
    try:
        value = hex_color.lstrip("#")
        r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
        r, g, b = (max(0, min(255, int(c * factor))) for c in (r, g, b))
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return hex_color


class TouchScroll(tk.Frame):
    """Scrollable area that responds to finger dragging as well as the wheel.

    Use .inner as the parent for content.
    """

    def __init__(self, master, bg=theme.BG, **kw):
        super().__init__(master, bg=bg, **kw)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview,
                                      width=18, troughcolor=bg, bd=0,
                                      relief="flat", activerelief="flat")
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self._on_scroll_set)

        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        self._drag_origin = None
        self._drag_moved = False
        for widget in (self.canvas, self.inner):
            widget.bind("<ButtonPress-1>", self._on_press, add="+")
            widget.bind("<B1-Motion>", self._on_drag, add="+")
            widget.bind("<ButtonRelease-1>", self._on_release, add="+")
            widget.bind("<MouseWheel>", self._on_wheel, add="+")
            widget.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-2, "units"), add="+")
            widget.bind("<Button-5>", lambda e: self.canvas.yview_scroll(2, "units"), add="+")

    # Hide the scrollbar when everything fits.
    def _on_scroll_set(self, first, last):
        self.scrollbar.set(first, last)
        if float(first) <= 0.0 and float(last) >= 1.0:
            self.scrollbar.pack_forget()
        elif not self.scrollbar.winfo_ismapped():
            self.scrollbar.pack(side="right", fill="y")

    def _on_inner_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)

    def _on_wheel(self, event):
        delta = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(delta * 2, "units")

    def _on_press(self, event):
        self._drag_origin = event.y_root
        self._drag_moved = False

    def _on_drag(self, event):
        if self._drag_origin is None:
            return
        delta = self._drag_origin - event.y_root
        if abs(delta) > 6:
            self._drag_moved = True
            self.canvas.yview_scroll(int(delta / 6), "units")
            self._drag_origin = event.y_root

    def _on_release(self, _event):
        self._drag_origin = None

    def scroll_to_top(self):
        self.canvas.yview_moveto(0.0)

    def clear(self):
        for child in self.inner.winfo_children():
            child.destroy()


class TouchScrollX(tk.Frame):
    """Horizontally scrollable strip, draggable with a finger.

    Use .inner as the parent for content.
    """

    def __init__(self, master, bg=theme.BG, height=56, arrows=False, **kw):
        super().__init__(master, bg=bg, **kw)
        if arrows:
            # Tap targets for people who do not realise the strip can be dragged.
            for symbol, amount in (("›", 4), ("‹", -4)):
                TouchButton(self, text=symbol, font=(theme.PREFERRED_FAMILIES[0], 14, "bold"),
                            bg=theme.SURFACE, fg=theme.MUTED, padx=8, pady=4,
                            command=lambda a=amount: self.scroll_x(a)).pack(
                    side="right", padx=(3, 0), fill="y")
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, height=height)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._origin = None
        for widget in (self.canvas, self.inner):
            widget.bind("<ButtonPress-1>", self._on_press, add="+")
            widget.bind("<B1-Motion>", self._on_drag, add="+")
            widget.bind("<MouseWheel>", self._on_wheel, add="+")

    def _on_inner_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._window, height=event.height)

    def _on_wheel(self, event):
        self.canvas.xview_scroll(-2 if event.delta > 0 else 2, "units")

    def _on_press(self, event):
        self._origin = event.x_root

    def _on_drag(self, event):
        if self._origin is None:
            return
        delta = self._origin - event.x_root
        if abs(delta) > 4:
            self.canvas.xview_scroll(int(delta / 4), "units")
            self._origin = event.x_root

    def scroll_x(self, amount: int):
        self.canvas.xview_scroll(amount, "units")

    def clear(self):
        for child in self.inner.winfo_children():
            child.destroy()


class TapTile(tk.Frame):
    """Multi-line tappable panel.

    tk.Button only supports a single font, so phrase tiles are frames holding
    several labels.  This class gives them button behaviour: a pressed look, a
    tap callback, and finger dragging that scrolls the parent instead of
    firing the tap.
    """

    def __init__(self, master, bg=theme.SURFACE, active=None, command=None,
                 scroller=None, axis="y", **kw):
        kw.setdefault("highlightthickness", 1)
        kw.setdefault("highlightbackground", theme.BORDER)
        super().__init__(master, bg=bg, **kw)
        self._bg = bg
        self._active = active or _shade(bg, 0.92)
        self.command = command
        self.scroller = scroller
        self.axis = axis
        self._origin = None
        self._dragged = False
        self.bind_recursive(self)

    def bind_recursive(self, widget):
        widget.bind("<ButtonPress-1>", self._on_press, add="+")
        widget.bind("<B1-Motion>", self._on_motion, add="+")
        widget.bind("<ButtonRelease-1>", self._on_release, add="+")
        for child in widget.winfo_children():
            self.bind_recursive(child)

    def _paint(self, color):
        self.configure(bg=color)
        for child in self.winfo_children():
            try:
                child.configure(bg=color)
            except tk.TclError:
                pass

    def _on_press(self, event):
        self._origin = (event.x_root, event.y_root)
        self._dragged = False
        self._paint(self._active)

    def _on_motion(self, event):
        if self._origin is None:
            return
        dx = self._origin[0] - event.x_root
        dy = self._origin[1] - event.y_root
        delta = dy if self.axis == "y" else dx
        if abs(delta) > 8:
            self._dragged = True
            self._paint(self._bg)
            if self.scroller is not None:
                canvas = getattr(self.scroller, "canvas", None)
                if canvas is not None:
                    if self.axis == "y":
                        canvas.yview_scroll(int(delta / 8), "units")
                    else:
                        canvas.xview_scroll(int(delta / 8), "units")
            self._origin = (event.x_root, event.y_root)

    def _on_release(self, _event):
        was_pressed = self._origin is not None
        self._origin = None
        self._paint(self._bg)
        if was_pressed and not self._dragged and self.command:
            self.command()

    def set_bg(self, color):
        self._bg = color
        self._active = _shade(color, 0.92)
        self._paint(color)


class SegmentedControl(tk.Frame):
    """Row of mutually exclusive chips - used for the language selector."""

    def __init__(self, master, options, value, command, th,
                 bg=theme.BG, pady=6, padx=12, font=None):
        super().__init__(master, bg=bg)
        self.options = list(options)        # [(key, label), ...]
        self.command = command
        self.value = value
        self._buttons: dict[str, TouchButton] = {}
        font = font or th.body_b()
        for key, label in self.options:
            btn = TouchButton(self, text=label, font=font, padx=padx, pady=pady,
                              command=lambda k=key: self._select(k))
            btn.pack(side="left", padx=(0, 6))
            self._buttons[key] = btn
        self._refresh()

    def _select(self, key):
        self.value = key
        self._refresh()
        if self.command:
            self.command(key)

    def set(self, key):
        self.value = key
        self._refresh()

    def _refresh(self):
        for key, btn in self._buttons.items():
            if key == self.value:
                btn.set_bg(theme.ACCENT)
                btn.configure(fg=theme.INVERSE)
            else:
                btn.set_bg(theme.SURFACE)
                btn.configure(fg=theme.MUTED)


class Toast(tk.Label):
    """Short status message that fades out on its own."""

    def __init__(self, master, th):
        super().__init__(master, text="", bg=theme.TEXT, fg=theme.INVERSE,
                         font=th.body_b(), padx=18, pady=10)
        self._job = None

    def show(self, message: str, ms: int = 1800, bg: str = theme.TEXT):
        # Anchored to the top: the lower half of the screen is the keyboard,
        # and a toast there would swallow taps on the space bar.
        self.configure(text=message, bg=bg)
        self.place(relx=0.5, rely=0.01, anchor="n")
        self.lift()
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(ms, self.hide)

    def hide(self):
        self._job = None
        self.place_forget()


class ConfirmDialog(tk.Toplevel):
    """Modal yes/no dialog with touch-sized buttons."""

    def __init__(self, master, th, message, yes_text="Yes", no_text="No",
                 danger=False):
        super().__init__(master)
        self.result = False
        self.transient(master)
        self.configure(bg=theme.SURFACE, padx=24, pady=24)
        self.overrideredirect(True)
        tk.Label(self, text=message, bg=theme.SURFACE, fg=theme.TEXT,
                 font=th.h2(), wraplength=420, justify="center").pack(pady=(0, 20))
        row = tk.Frame(self, bg=theme.SURFACE)
        row.pack()
        TouchButton(row, text=no_text, font=th.body_b(), bg=theme.SURFACE_ALT,
                    fg=theme.TEXT, padx=28, pady=12,
                    command=self._no).pack(side="left", padx=8)
        TouchButton(row, text=yes_text, font=th.body_b(),
                    bg=theme.DANGER if danger else theme.ACCENT, fg=theme.INVERSE,
                    padx=28, pady=12, command=self._yes).pack(side="left", padx=8)
        self.update_idletasks()
        self._center(master)
        self.grab_set()

    def _center(self, master):
        w, h = self.winfo_width(), self.winfo_height()
        x = master.winfo_rootx() + (master.winfo_width() - w) // 2
        y = master.winfo_rooty() + (master.winfo_height() - h) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")

    def _yes(self):
        self.result = True
        self.destroy()

    def _no(self):
        self.result = False
        self.destroy()

    @classmethod
    def ask(cls, master, th, message, yes_text="Yes", no_text="No", danger=False) -> bool:
        dialog = cls(master, th, message, yes_text, no_text, danger)
        master.wait_window(dialog)
        return dialog.result
