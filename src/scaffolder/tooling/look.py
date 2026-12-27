"""Look of the setup window: colours, sizes, fonts and smooth rounded shapes, using only tkinter.

Sizes are in pixels at 100% display scaling; Look.px() converts them. Selection is green because red
reads as an error; garnet is kept for the brand mark and links.
"""
import functools
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

BG, PANEL, CARD, LINE, LINE2 = "#EBECF0", "#FFFFFF", "#FAFAFC", "#ECECF1", "#D3D4DB"
TEXT, MUTED, FAINT, FOCUS = "#18161D", "#5F5D68", "#6F6D7B", "#8A8896"
GREEN, GREEN2, TINT, GREY, WARN = "#15803D", "#116932", "#F3FAF5", "#E9EAEE", "#8A4B00"
GARNET, GOLD = "#A02838", "#B09050"
FONT = "Segoe UI"
FONTS = {"question": (36, 0), "heading": (20, 0), "title": (15, 1), "help": (15, 0), "body": (14, 0),
         "strong": (14, 1), "step": (13, 1), "small": (13, 0)}     # name: (size, medium weight)
ICON = (
    "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAACXBIWXMAAAsTAAALEwEAmpwYAAAB6UlEQVRYhe2WPWgVQRSFrz87"
    "58xahICJhWHu7FNBHqgkKQxiEMRGgmCQZyGkUgR/kASJCWiVFBYWSqxsBAvLgIWgYKGCFoLYWliJWFpYCILRJysWD7N/z+xEi3fg"
    "lDvnmzv3Xlakp57+JyXGHDuQDC7fuDT+Ic+XW8NTQcIbxuzy5Mr4jsH2g1vHc33/+sT3i5P7JmoHUGsnPdkuA0h9b/HoyszJkbFa"
    "ARJrWynAfre1fXv2cKkXzox9bg70H3RxPFrVasxuEdlUCOBDG3ijIvx3AGQ7AY6EBPiiwDMllxRYUPLdKgBrWyEA3npyapvIls5z"
    "lXwSHEDJOztFkNVbQQGU/KbkqcyuXgeAHw44XRQeFECtnS7J3uCARIFX9QMAN/NSD4ls9uSsBz7mjuFaAJRcSm+XFT4kYpV8XHbG"
    "XwEo+dWTV/Ju3hQxnnxU5RKVARR478mHSl4dsna7FMiTd6s+YTcVmCsK7Qi/1k0D1wqg1k5nTYgHzv72ciiAjQospvvgz+9cX19/"
    "R3XmagdwcTzigRd5Je4EUHJ+zQCjIlEjivYocM6TT0tHNY6HHdBwxjQ98LISgLP2RMbC+ZQ63fndNFmZ06zVFYiivXWGFDmtZmZX"
    "OeCCAs898DqEf/2oAOcLGrsnWXf9BGInTgd6k1LVAAAAAElFTkSuQmCC"
)


def rgb(value: str) -> tuple:
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def mix(under, over, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(under, over))


def picture(root, width, height, pixel):
    """Build an image from a function returning an (r, g, b) for each pixel centre."""
    image = tk.PhotoImage(master=root, width=width, height=height)
    rows = ("{" + " ".join("#%02x%02x%02x" % pixel(x + .5, y + .5) for x in range(width)) + "}" for y in range(height))
    image.put(" ".join(rows))
    return image


def rounded(root, radius, middle, outside, fill, edge=None, thick=0.0):
    """Smooth rounded rectangle. ttk fills space by repeating the middle, so a large middle keeps drawing fast."""
    size = 2 * radius + 4
    out, inner, line, half = rgb(outside), rgb(fill), rgb(edge or fill), size / 2

    def pixel(x, y):
        dx, dy = max(abs(x - half) - half + radius, 0), max(abs(y - half) - half + radius, 0)
        far = max(abs(x - half), abs(y - half)) - half
        depth = (dx * dx + dy * dy) ** .5 - radius if dx and dy else far     # below 0 is inside
        colour = mix(line, inner, min(1, max(0, .5 - (depth + thick)))) if edge else inner
        return "#%02x%02x%02x" % mix(out, colour, min(1, max(0, .5 - depth)))

    wide, tall = middle
    rows = []
    for y in range(size):
        row = [pixel(x + .5, y + .5) for x in range(size)]
        text = "{" + " ".join(row[:radius + 2] + [row[radius + 2]] * wide + row[radius + 2:]) + "}"
        rows += [text] * (tall + 1 if y == radius + 2 else 1)
    image = tk.PhotoImage(master=root, width=size + wide, height=size + tall)
    image.put(" ".join(rows))
    return image


def strokes(root, size, background, colour, lines, width, disc=None):
    """Smooth icon from line segments, optionally on a filled circle."""
    back, ink = rgb(background), rgb(colour)

    def pixel(x, y):
        base = back
        if disc:
            base = mix(back, rgb(disc), min(1, max(0, size / 2 - ((x - size / 2) ** 2 + (y - size / 2) ** 2) ** .5)))
        near = 1e9
        for x1, y1, x2, y2 in lines:
            vx, vy = x2 - x1, y2 - y1
            t = min(1, max(0, ((x - x1) * vx + (y - y1) * vy) / (vx * vx + vy * vy)))
            near = min(near, ((x - x1 - t * vx) ** 2 + (y - y1 - t * vy) ** 2) ** .5)
        return mix(base, ink, min(1, max(0, width / 2 + .5 - near)))
    return picture(root, size, size, pixel)


class Paragraph(tk.Canvas):
    """Wrapped text with an exact line height, which ordinary labels cannot do. Runs are (text, font, colour)."""

    def __init__(self, parent, runs, leading, background, balance=False):
        super().__init__(parent, background=background, highlightthickness=0, bd=0, height=leading, width=10,
                         takefocus=0)
        self.runs, self.leading, self.balance, self.seen = runs, leading, balance, 0
        self.bind("<Configure>", lambda e: self.flow(e.width))

    def text(self) -> str:
        return " ".join(text for text, _, _ in self.runs)

    def change(self, runs: list) -> None:
        """Show different text at the current width."""
        width, self.runs, self.seen = self.seen, runs, 0
        self.flow(width)

    def lines(self, width: int) -> list:
        rows, row, used = [], [], 0
        for text, font, colour in self.runs:
            space = font.measure(" ")
            for word in text.split():
                for piece in self.pieces(word, font, width):
                    size = font.measure(piece)
                    if row and used + size > width:
                        rows.append(row)
                        row, used = [], 0
                    row.append((piece, font, colour))
                    used += size + space
        return rows + [row] if row else rows

    @staticmethod
    def pieces(word, font, width):
        """Break a word, such as a long folder path, that is wider than a whole line."""
        while len(word) > 1 and font.measure(word) > width:
            end = len(word) - 1
            while end > 1 and font.measure(word[:end]) > width:
                end -= 1
            yield word[:end]
            word = word[end:]
        yield word

    def flow(self, width: int) -> None:
        if width == self.seen or width < 20:
            return
        self.seen = width
        rows = self.lines(width)
        if self.balance and len(rows) > 1:                    # even out the last line of a heading
            narrow = width
            while narrow > width // 2 and len(self.lines(narrow - 4)) == len(rows):
                narrow -= 4
            rows = self.lines(narrow)
        self.delete("all")
        for n, row in enumerate(rows):
            x, at = 0, 0
            while at < len(row):                              # draw neighbours in one style together
                font, colour, words = row[at][1], row[at][2], []
                while at < len(row) and row[at][1] is font and row[at][2] == colour:
                    words.append(row[at][0])
                    at += 1
                text = " ".join(words)
                self.create_text(x, n * self.leading + self.leading / 2, text=text, font=font, fill=colour, anchor="w")
                x += font.measure(text + " ")
        tail = max((font.metrics("linespace") for _, font, _ in self.runs), default=0) - self.leading
        self.configure(height=len(rows) * self.leading + max(0, round(tail / 2) + 1))   # room for g, j and y


class Fitted(tk.Label):
    """One-line label that ends in an ellipsis when it does not fit."""

    def __init__(self, parent, text, font, colour, background):
        super().__init__(parent, text=text, font=font, foreground=colour, background=background, bd=0, padx=0,
                         pady=0, anchor="w")
        self.whole, self.face = text, font
        self.bind("<Configure>", lambda e: self.fit(e.width))

    def fit(self, width: int) -> None:
        text = self.whole
        while len(text) > 1 and self.face.measure(text) > width:
            text = text[:-2].rstrip(" ,") + "\u2026"
        if text != self.cget("text"):
            self.configure(text=text)


class Still:
    """Holds a picture of the window in front of it while the real one is redrawn, so no half-drawn screen shows.

    Tk paints every widget separately, which people see as a flicker. Windows only; elsewhere it does nothing.
    """

    def __init__(self, root: tk.Tk):
        self.root, self.cover, self.depth = root, None, 0

    def __enter__(self):
        self.depth += 1
        if self.depth == 1 and sys.platform == "win32" and self.root.winfo_viewable():
            self._hold()

    def __exit__(self, *error):
        try:
            if self.depth == 1 and self.cover is not None and self.cover.winfo_viewable():
                self.root.update()                            # wrap the text, then paint everything behind the picture
                self.root.update()
                self._shown()
                self.cover.withdraw()
        except tk.TclError:                                   # the window was closed meanwhile
            pass
        finally:
            self.depth -= 1

    @staticmethod
    def _shown():
        """Wait until Windows has put everything drawn so far on the screen (one frame at most)."""
        import ctypes
        try:
            ctypes.WinDLL("dwmapi").DwmFlush()
        except (AttributeError, OSError):
            pass

    def _hold(self):
        import ctypes
        from ctypes import wintypes
        root = self.root
        if self.cover is None:
            self.cover = tk.Toplevel(root, background="")     # no background: Tk never paints over the picture
            self.cover.withdraw()
            self.cover.overrideredirect(True)
            self.cover.transient(root)
        wide, tall = root.winfo_width(), root.winfo_height()
        self.cover.attributes("-alpha", 0)                    # invisible until the picture is in place
        self.cover.geometry(f"{wide}x{tall}+{root.winfo_rootx()}+{root.winfo_rooty()}")
        self.cover.deiconify()
        self.cover.update_idletasks()
        self.cover.attributes("-topmost", root.attributes("-topmost"))
        self.cover.lift()                                     # an undecorated window can open behind its owner
        user, gdi = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
        user.GetDC.restype, user.GetDC.argtypes = wintypes.HDC, [wintypes.HWND]
        user.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        gdi.BitBlt.argtypes = [wintypes.HDC, *[ctypes.c_int] * 4, wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
        source, target = root.winfo_id(), self.cover.winfo_id()
        from_dc, to_dc = user.GetDC(source), user.GetDC(target)
        copied = gdi.BitBlt(to_dc, 0, 0, wide, tall, from_dc, 0, 0, 0x00CC0020)
        user.ReleaseDC(source, from_dc)
        user.ReleaseDC(target, to_dc)
        if copied:
            self.cover.attributes("-alpha", 1)
            self._shown()
        else:
            self.cover.withdraw()


def steady(method):
    """Run a window method behind a still picture (see Still)."""
    @functools.wraps(method)
    def run(self, *args, **more):
        with self.still:
            return method(self, *args, **more)
    return run


class Look:
    """Fonts, images and ttk styles for one window."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.scale = max(1.0, root.winfo_fpixels("1i") / 96)
        heavy = f"{FONT} Semibold" if f"{FONT} Semibold" in tkfont.families(root) else FONT
        self.f = {name: tkfont.Font(root, family=heavy if medium else FONT, size=-self.px(size))
                  for name, (size, medium) in FONTS.items()}
        self.f["link"] = tkfont.Font(root, family=heavy, size=-self.px(14), underline=True)
        self.images = {}
        self._shapes()
        self._controls()
        self._icons()

    def px(self, size: float) -> int:
        return round(size * self.scale)

    def inset(self, font: str, height: int) -> int:
        """Padding that makes a one-line control exactly this tall, whatever the font."""
        return max(0, (self.px(height) - self.f[font].metrics("linespace")) // 2)

    def _shape(self, name, radius, middle, *looks):
        """Looks are (state or None, outside, fill, edge, thickness); the first is the normal one."""
        made = [(state, rounded(self.root, self.px(radius), middle, *look)) for state, *look in looks]
        self.images[name] = made
        ttk.Style(self.root).element_create(name, "image", made[0][1], *made[1:], border=self.px(radius) + 1,
                                            padding=0, width=0, height=0, sticky="nsew")

    def _shapes(self):
        one, line = max(1, self.scale), 1.5 * self.scale
        self._shape("Panel.bg", 24, (600, 400), (None, BG, PANEL))
        self._shape("Card.bg", 12, (500, 60), (None, PANEL, CARD, LINE, one),
                    (("selected", "focus"), PANEL, TINT, GREEN2, 2.5 * self.scale), ("selected", PANEL, TINT, GREEN, line),
                    ("focus", PANEL, CARD, FOCUS, line), ("active", PANEL, CARD, LINE2, one))
        self._shape("Grey.bg", 10, (120, 40), (None, PANEL, GREY), ("focus", PANEL, GREY, FOCUS, line))
        self._shape("Green.bg", 10, (120, 40), (None, PANEL, GREEN), ("focus", PANEL, GREEN2, "#0A3D1E", 2 * self.scale),
                    ("active", PANEL, GREEN2))
        self._shape("Plain.bg", 10, (120, 40), (None, PANEL, PANEL, LINE2, one), ("focus", PANEL, PANEL, FOCUS, line),
                    ("active", PANEL, CARD, LINE2, one))
        self._shape("Field.bg", 10, (500, 40), (None, PANEL, PANEL, LINE2, one), ("focus", PANEL, PANEL, FOCUS, line))
        self._shape("Slim.thumb", 3, (8, 200), (None, PANEL, LINE2), ("active", PANEL, FAINT))
        for back in (PANEL, CARD, TINT):
            self._shape(f"Link{back[1:]}.bg", 6, (80, 20), (None, back, back), ("focus", back, back, FOCUS, line))

    def _controls(self):
        p, s = self.px, ttk.Style(self.root)

        def button(name, shape, ink, font, padding, back=PANEL, hover=None):
            s.layout(f"{name}.TButton", [(f"{shape}.bg", {"sticky": "nsew", "children": [
                ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
            s.configure(f"{name}.TButton", font=self.f[font], foreground=ink, background=back, padding=padding,
                        anchor="center", width=0)
            s.map(f"{name}.TButton", background=[], foreground=[("active", hover or ink)])

        for name in ("Panel", "Card"):
            s.layout(f"{name}.TFrame", [(f"{name}.bg", {"sticky": "nsew"})])
        roomy = (p(24), self.inset("title", 44))
        button("Grey", "Grey", MUTED, "title", roomy)
        button("Green", "Green", "#FFFFFF", "title", roomy)
        button("Plain", "Plain", TEXT, "title", roomy)
        button("Small", "Plain", MUTED, "step", (p(12), self.inset("step", 28)), hover=TEXT)
        for back in (PANEL, CARD, TINT):
            button(f"Link{back[1:]}", f"Link{back[1:]}", GARNET, "link", (p(3), p(1)), back, TEXT)
        s.layout("Field.TEntry", [("Field.bg", {"sticky": "nsew", "children": [
            ("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]})]})])
        s.configure("Field.TEntry", padding=(p(14), self.inset("help", 44)), foreground=TEXT, fieldbackground=PANEL,
                    background=PANEL, selectbackground=GREEN, selectforeground="#FFFFFF", insertcolor=TEXT,
                    insertwidth=max(1, p(1)))
        s.layout("Slim.Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "nsew", "children": [
            ("Slim.thumb", {"sticky": "nsew", "expand": 1})]})])
        s.configure("Slim.Vertical.TScrollbar", troughcolor=PANEL, bordercolor=PANEL, background=PANEL, borderwidth=0,
                    troughrelief="flat", relief="flat")

    def _icons(self):
        r, line = self.root, 1.5 * self.scale
        z = self.px(16)
        a, b, mid = z * .16, z * .84, z / 2
        for back in (CARD, TINT):
            self.images["plus" + back] = strokes(r, z, back, FAINT, [(a, mid, b, mid), (mid, a, mid, b)], line)
            self.images["minus" + back] = strokes(r, z, back, FAINT, [(a, mid, b, mid)], line)
        d = self.px(20)
        self.images["tick"] = strokes(r, d, TINT, "#FFFFFF", [(d * .31, d * .52, d * .44, d * .65),
                                                              (d * .44, d * .65, d * .70, d * .37)], 1.75 * self.scale, GREEN)
        d, k = self.px(8), self.px(4)

        def mark(ink):                                        # the logo's square: only one corner is rounded
            return lambda x, y: mix(rgb(PANEL), rgb(ink), min(1, max(0, k + .5 - (
                (x - d + k) ** 2 + (y - d + k) ** 2) ** .5)) if x > d - k and y > d - k else 1)
        self.images["mark"] = picture(r, d, d, mark(GARNET))
        self.images["gold"] = picture(r, d, d, mark(GOLD))
        self.images["icon"] = tk.PhotoImage(master=r, data=ICON)
