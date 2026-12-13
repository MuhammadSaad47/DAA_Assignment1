"""gui_visualizer.py - BONUS: menu-based GUI that animates the six sorting algorithms.

How it works:
  1. When you press Start, the chosen algorithm (from sorting_steps.py) runs
     on a copy of the array and we record every Step it yields.
  2. A Tkinter timer (`after`) then plays the steps back one by one: it applies
     swaps/writes to the bars and colours them by what is happening.
  3. Under the bars, a "structure view" (structure_views.py) draws how the
     algorithm thinks: pointers, the merge-sort recursion tree, the quick-sort
     partition, the heap as a binary tree.
  4. Pause stops the timer, Step plays one step, Back undoes one step
     (by replaying all earlier steps), Reset goes back to the start.

Run:  python python/gui_visualizer.py
Keyboard: Space = start/pause, Right / Left arrow = step forward / back, R = reset
"""
import random
import re
import tkinter as tk
from tkinter import messagebox, ttk

from sorting_steps import ALGORITHMS, INFO, PSEUDOCODE, apply_step, is_sorted
from structure_views import COLORS, make_view   # colour coding + "how it works" views
LEGEND = [("default", "Unsorted"), ("compare", "Compare"), ("swap", "Swap"),
          ("write", "Write (shift/merge)"), ("special", "Pivot / key / min"),
          ("sorted", "Sorted (final)"), ("dim", "Not in sub-array")]

# speed name -> (milliseconds between ticks, steps per tick)
SPEEDS = {"Slow": (700, 1), "Normal": (150, 1), "Fast": (10, 3)}

MIN_SIZE, MAX_SIZE = 5, 100
BG = "#f4f6f9"


class SortingVisualizer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sorting Algorithm Visualizer - DAA Assignment 1")
        self.geometry("1540x940")
        self.minsize(1250, 800)
        self.configure(bg=BG)

        self.algorithm = tk.StringVar(value="Merge Sort")
        self.speed = tk.StringVar(value="Normal")
        self.size = tk.IntVar(value=16)

        self.original = []      # array as generated / entered
        self.view = []          # array as currently displayed
        self.steps = []         # recorded steps of the chosen algorithm
        self.pos = 0            # index of the next step to play
        self.running = False
        self.after_id = None
        self.rects, self.value_texts, self.index_texts = [], [], []
        self.struct = make_view(self.algorithm.get())

        self._setup_style()
        self._build_menu()
        self._build_layout()
        self._bind_keys()

        self.algorithm.trace_add("write", lambda *_: self.on_algorithm_change())
        self.generate("random")
        self.on_algorithm_change()

    # ======================================================================
    # UI construction
    # ======================================================================
    def _setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=BG, font=("Helvetica", 11))
        style.configure("TLabelframe", background=BG)
        style.configure("TLabelframe.Label", background=BG, font=("Helvetica", 11, "bold"))
        style.configure("Toolbutton", padding=(10, 6), font=("Helvetica", 11))
        style.map("Toolbutton", background=[("selected", "#2f6fdb")], foreground=[("selected", "white")])
        style.configure("Accent.TButton", font=("Helvetica", 11, "bold"))
        style.configure("Title.TLabel", font=("Helvetica", 18, "bold"))
        style.configure("Msg.TLabel", font=("Helvetica", 13), foreground="#1c2024")
        style.configure("Small.TLabel", font=("Helvetica", 10), foreground="#555")
        style.configure("green.Horizontal.TProgressbar", background=COLORS["sorted"])

    def _build_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New random array", command=lambda: self.generate("random"))
        file_menu.add_command(label="New sorted array", command=lambda: self.generate("sorted"))
        file_menu.add_command(label="New reverse-sorted array", command=lambda: self.generate("reverse"))
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        algo_menu = tk.Menu(menubar, tearoff=0)
        for name in ALGORITHMS:
            algo_menu.add_radiobutton(label=name, variable=self.algorithm, value=name)
        menubar.add_cascade(label="Algorithm", menu=algo_menu)

        speed_menu = tk.Menu(menubar, tearoff=0)
        for name in SPEEDS:
            speed_menu.add_radiobutton(label=name, variable=self.speed, value=name)
        menubar.add_cascade(label="Speed", menu=speed_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="How to use", command=self.show_help)
        menubar.add_cascade(label="Help", menu=help_menu)
        self.config(menu=menubar)

    def _build_layout(self):
        # ----- left: controls -----
        left = ttk.Frame(self, padding=12)
        left.pack(side=tk.LEFT, fill=tk.Y)

        box = ttk.LabelFrame(left, text="1. Algorithm", padding=8)
        box.pack(fill=tk.X, pady=(0, 10))
        for name in ALGORITHMS:
            ttk.Radiobutton(box, text=name, value=name, variable=self.algorithm,
                            style="Toolbutton").pack(fill=tk.X, pady=2)

        box = ttk.LabelFrame(left, text="2. Input array", padding=8)
        box.pack(fill=tk.X, pady=(0, 10))
        row = ttk.Frame(box)
        row.pack(fill=tk.X)
        ttk.Label(row, text="Size:").pack(side=tk.LEFT)
        ttk.Spinbox(row, from_=MIN_SIZE, to=MAX_SIZE, textvariable=self.size, width=6).pack(side=tk.LEFT, padx=6)
        ttk.Label(row, text=f"({MIN_SIZE}-{MAX_SIZE}, best ≤ 32)", style="Small.TLabel").pack(side=tk.LEFT)
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=(6, 0))
        for label, kind in (("Random", "random"), ("Sorted", "sorted"), ("Reversed", "reverse")):
            ttk.Button(row, text=label, width=8, command=lambda k=kind: self.generate(k)).pack(side=tk.LEFT, padx=1)
        ttk.Label(box, text="Your own array (comma separated):", style="Small.TLabel").pack(anchor=tk.W, pady=(10, 2))
        self.custom_entry = ttk.Entry(box)
        self.custom_entry.insert(0, "38, 27, 43, 3, 9, 82, 10")
        self.custom_entry.pack(fill=tk.X)
        self.custom_entry.bind("<Return>", lambda e: self.use_custom())
        ttk.Button(box, text="Use my array", command=self.use_custom).pack(fill=tk.X, pady=(4, 0))

        box = ttk.LabelFrame(left, text="3. Speed", padding=8)
        box.pack(fill=tk.X, pady=(0, 10))
        row = ttk.Frame(box)
        row.pack(fill=tk.X)
        for name in SPEEDS:
            ttk.Radiobutton(row, text=name, value=name, variable=self.speed,
                            style="Toolbutton").pack(side=tk.LEFT, expand=True, fill=tk.X, padx=1)

        box = ttk.LabelFrame(left, text="4. Controls", padding=8)
        box.pack(fill=tk.X)
        self.start_btn = ttk.Button(box, text="▶  Start", style="Accent.TButton", command=self.start_pause)
        self.start_btn.pack(fill=tk.X, pady=2)
        row = ttk.Frame(box)
        row.pack(fill=tk.X, pady=2)
        ttk.Button(row, text="◀  Back", command=self.step_back).pack(side=tk.LEFT, expand=True, fill=tk.X)
        ttk.Button(row, text="Step  ▶", command=self.step_once).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(4, 0))
        ttk.Button(box, text="⟲  Reset", command=self.reset).pack(fill=tk.X, pady=2)
        ttk.Label(box, text="Keys: Space = start/pause\n← / → = step back / forward\nR = reset",
                  style="Small.TLabel").pack(anchor=tk.W, pady=(6, 0))

        # ----- right: algorithm info + pseudocode -----
        right = ttk.Frame(self, padding=12, width=470)
        right.pack(side=tk.RIGHT, fill=tk.Y)
        right.pack_propagate(False)

        box = ttk.LabelFrame(right, text="About this algorithm", padding=8)
        box.pack(fill=tk.X)
        self.info_labels = {}
        grid = ttk.Frame(box)
        grid.pack(fill=tk.X)
        for r, (key, text) in enumerate((("best", "Best case"), ("avg", "Average case"),
                                         ("worst", "Worst case"), ("space", "Extra space"),
                                         ("stable", "Stable"))):
            ttk.Label(grid, text=text + ":", style="Small.TLabel").grid(row=r, column=0, sticky=tk.W)
            self.info_labels[key] = ttk.Label(grid, font=("Helvetica", 11, "bold"))
            self.info_labels[key].grid(row=r, column=1, sticky=tk.W, padx=8)
        self.idea_label = ttk.Label(box, wraplength=430, justify=tk.LEFT)
        self.idea_label.pack(fill=tk.X, pady=(8, 0))

        box = ttk.LabelFrame(right, text="Pseudocode (current line highlighted)", padding=8)
        box.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        self.code = tk.Text(box, font=("Courier", 10), wrap=tk.NONE, height=14, bg="white",
                            relief=tk.FLAT, padx=6, pady=6, cursor="arrow")
        self.code.pack(fill=tk.BOTH, expand=True)
        self.code.tag_configure("current", background="#ffe58a")
        self.code.tag_configure("lineno", foreground="#999")

        # ----- centre: title, bars, legend, message, progress -----
        center = ttk.Frame(self, padding=(4, 12))
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.title_label = ttk.Label(center, style="Title.TLabel")
        self.title_label.pack(anchor=tk.W)

        # bars (top) + structure view (bottom) share the free height 1 : 3
        views = ttk.Frame(center)
        views.pack(fill=tk.BOTH, expand=True, pady=(6, 4))
        views.columnconfigure(0, weight=1)
        views.rowconfigure(0, weight=1, minsize=120)
        views.rowconfigure(1, weight=3, minsize=330)
        self.canvas = tk.Canvas(views, bg="white", highlightthickness=1, highlightbackground="#dde3ea")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self.rebuild_bars())
        self.canvas.bind("<Button-1>", lambda e: self.focus_set())   # give keys back to shortcuts
        self.struct_box = ttk.LabelFrame(views, text="How it works", padding=2)
        self.struct_box.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.struct_canvas = tk.Canvas(self.struct_box, bg="white", highlightthickness=0)
        self.struct_canvas.pack(fill=tk.BOTH, expand=True)
        self.struct_canvas.bind("<Configure>", lambda e: self.draw_structure())
        self.struct_canvas.bind("<Button-1>", lambda e: self.focus_set())

        legend_rows = [ttk.Frame(center), ttk.Frame(center)]
        for row in legend_rows:
            row.pack(fill=tk.X)
        for k, (key, text) in enumerate(LEGEND):
            legend = legend_rows[0] if k < 4 else legend_rows[1]
            sw = tk.Canvas(legend, width=14, height=14, bg=BG, highlightthickness=0)
            sw.create_rectangle(1, 1, 13, 13, fill=COLORS[key], outline="")
            sw.pack(side=tk.LEFT, padx=(6, 3))
            ttk.Label(legend, text=text, style="Small.TLabel").pack(side=tk.LEFT, padx=(0, 6))

        msg_box = ttk.LabelFrame(center, text="What is happening now", padding=8)
        msg_box.pack(fill=tk.X, pady=(8, 4))
        self.message = ttk.Label(msg_box, style="Msg.TLabel", wraplength=700, justify=tk.LEFT)
        self.message.pack(anchor=tk.W, fill=tk.X)
        msg_box.bind("<Configure>", lambda e: self.message.config(wraplength=max(e.width - 30, 200)))

        self.progress = ttk.Progressbar(center, style="green.Horizontal.TProgressbar")
        self.progress.pack(fill=tk.X, pady=(4, 2))
        self.status = ttk.Label(center, style="Small.TLabel")
        self.status.pack(anchor=tk.W)

    def _bind_keys(self):
        def shortcut(action):
            def handler(event):
                # ignore keys typed into the text boxes
                if not isinstance(event.widget, (ttk.Entry, ttk.Spinbox, tk.Entry)):
                    action()
            return handler
        self.bind("<space>", shortcut(self.start_pause))
        self.bind("<Right>", shortcut(self.step_once))
        self.bind("<Left>", shortcut(self.step_back))
        self.bind("<r>", shortcut(self.reset))
        self.bind("<R>", shortcut(self.reset))

    # ======================================================================
    # Array input
    # ======================================================================
    def generate(self, kind):
        try:
            n = int(self.size.get())
        except (tk.TclError, ValueError):
            n = 25
        n = max(MIN_SIZE, min(MAX_SIZE, n))
        self.size.set(n)
        if kind == "random":
            arr = [random.randint(5, 99) for _ in range(n)]
        elif kind == "sorted":
            arr = [int(5 + 94 * (i + 1) / n) for i in range(n)]
        else:
            arr = [int(5 + 94 * (n - i) / n) for i in range(n)]
        self.load_array(arr)

    def use_custom(self):
        text = self.custom_entry.get().strip()
        try:
            arr = [int(x) for x in re.split(r"[,\s]+", text) if x]
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter whole numbers separated by commas,\n"
                                                  "for example: 38, 27, 43, 3, 9")
            return
        if not 2 <= len(arr) <= MAX_SIZE:
            messagebox.showerror("Invalid input", f"Please enter between 2 and {MAX_SIZE} numbers.")
            return
        if any(abs(x) > 9999 for x in arr):
            messagebox.showerror("Invalid input", "Please keep numbers between -9999 and 9999.")
            return
        self.load_array(arr)
        self.focus_set()

    def load_array(self, arr):
        self.original = arr[:]
        self.reset()

    # ======================================================================
    # Playback
    # ======================================================================
    def on_algorithm_change(self):
        name = self.algorithm.get()
        info = INFO[name]
        self.title_label.config(text=name)
        for key in ("best", "avg", "worst", "space", "stable"):
            self.info_labels[key].config(text=info[key])
        self.idea_label.config(text=info["idea"])
        self.code.config(state=tk.NORMAL)
        self.code.delete("1.0", tk.END)
        for i, line in enumerate(PSEUDOCODE[name], start=1):
            self.code.insert(tk.END, f"{i:>2}  ", "lineno")
            self.code.insert(tk.END, line + "\n")
        self.code.config(state=tk.DISABLED)
        self.struct_box.config(text={
            "Merge Sort": "How it works: recursion tree (split ↓, merge ↑)",
            "Quick Sort": "How it works: partition around the pivot + recursion tree",
            "Heap Sort": "How it works: the array as a binary max-heap",
        }.get(name, "How it works: array and pointers"))
        self.reset()

    def reset_state(self):
        """Back to the original array (the recorded steps are kept)."""
        self.view = self.original[:]
        self.pos = 0
        self.highlight = {}           # index -> "compare" / "swap" / "write" (this step only)
        self.special = set()          # pivot / key / current minimum (stays on)
        self.sorted_set = set()       # indices in their final position
        self.active = None            # (lo, hi) current sub-array, or None
        self.counts = {"compare": 0, "swap": 0, "write": 0}
        self.struct = make_view(self.algorithm.get())
        self.struct.reset(self.view)

    def reset(self):
        self.stop()
        self.steps = []
        self.reset_state()
        self.start_btn.config(text="▶  Start")
        self.set_code_line(None)
        self.message.config(text=f"Ready. Press Start to run {self.algorithm.get()} "
                                 f"on {len(self.view)} elements, or Step to go one operation at a time.")
        self.progress.config(value=0, maximum=1)
        self.update_status()
        self.rebuild_bars()

    def prepare(self):
        """Run the algorithm on a copy of the array and record all of its steps."""
        if not self.steps:
            work = self.original[:]
            self.steps = list(ALGORITHMS[self.algorithm.get()](work))
            self.progress.config(maximum=len(self.steps))

    def start_pause(self):
        if self.running:
            self.stop()
            self.start_btn.config(text="▶  Resume")
            self.message.config(text="Paused. Press Resume, or Step to advance one operation.")
            return
        if self.steps and self.pos >= len(self.steps):   # finished: start again
            self.reset()
        self.prepare()
        self.running = True
        self.start_btn.config(text="⏸  Pause")
        self.tick()

    def stop(self):
        self.running = False
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None

    def tick(self):
        delay, steps_per_tick = SPEEDS[self.speed.get()]
        for k in range(steps_per_tick):
            if self.pos >= len(self.steps):
                break
            self.play_step(draw=(k == steps_per_tick - 1 or self.pos == len(self.steps) - 1))
        if self.pos >= len(self.steps):
            self.finish()
            return
        self.after_id = self.after(delay, self.tick)

    def step_once(self):
        if self.running:
            self.stop()
            self.start_btn.config(text="▶  Resume")
        if self.steps and self.pos >= len(self.steps):
            return
        self.prepare()
        self.play_step()
        if self.pos >= len(self.steps):
            self.finish()
        else:
            self.start_btn.config(text="▶  Resume")

    def step_back(self):
        """Undo one step: start again from the original array and quietly replay pos-1 steps."""
        if self.running:
            self.stop()
        if self.pos == 0:
            return
        target = self.pos - 1
        self.reset_state()
        for _ in range(target):
            self.play_step(draw=False)
        if target:
            self.show_step(self.steps[target - 1])
        else:
            self.message.config(text="Back at the start. Press Step or Start.")
            self.set_code_line(None)
            self.progress.config(value=0)
            self.update_status()
            self.redraw()
        self.start_btn.config(text="▶  Resume")

    def play_step(self, draw=True):
        step = self.steps[self.pos]
        self.pos += 1
        apply_step(self.view, step)          # only swap / write change the array
        self.struct.apply(step, self.view)   # update the "how it works" model

        self.highlight = {}
        if step.kind in ("compare", "swap", "write", "insert"):
            kind = "write" if step.kind == "insert" else step.kind
            self.counts[kind] += 1
            for i in step.indices:
                self.highlight[i] = kind
            if step.kind in ("write", "insert"):
                self.special.clear()         # insertion: key has left its slot
        elif step.kind == "special":
            self.special = set(step.indices)
        elif step.kind == "sorted":
            self.sorted_set.update(step.indices)
            self.special -= set(step.indices)
            if len(self.sorted_set) == len(self.view):
                self.active = None
        elif step.kind == "range":
            self.active = step.indices
            self.special.clear()
        if draw:
            self.show_step(step)

    def show_step(self, step):
        self.message.config(text=step.message)
        self.set_code_line(step.line)
        self.progress.config(value=self.pos)
        self.update_status()
        self.redraw()

    def finish(self):
        self.stop()
        self.highlight, self.special, self.active = {}, set(), None
        self.sorted_set = set(range(len(self.view)))
        self.progress.config(maximum=max(len(self.steps), 1), value=len(self.steps))
        self.redraw()
        self.start_btn.config(text="▶  Run again")
        ok = is_sorted(self.view)
        self.message.config(
            text=f"✔ Finished!  is_sorted(A) = {ok}\n{self.counts['compare']} comparisons, "
                 f"{self.counts['swap']} swaps, {self.counts['write']} writes on {len(self.view)} elements.")
        self.update_status()

    def set_code_line(self, line):
        self.code.tag_remove("current", "1.0", tk.END)
        if line:
            self.code.tag_add("current", f"{line}.0", f"{line}.end+1c")
            self.code.see(f"{line}.0")

    def update_status(self):
        total = len(self.steps)
        pct = 100 * self.pos / total if total else 0
        step_txt = f"Step {self.pos} / {total}  ({pct:.0f}%)" if total else "Not started"
        self.status.config(
            text=f"{step_txt}     |     Comparisons: {self.counts['compare']}     Swaps: {self.counts['swap']}"
                 f"     Writes: {self.counts['write']}     |     In final position: "
                 f"{len(self.sorted_set)} / {len(self.view)}")

    # ======================================================================
    # Drawing
    # ======================================================================
    def rebuild_bars(self):
        """(Re)create one rectangle (+ labels) per element."""
        self.canvas.delete("all")
        n = len(self.view)
        self.rects = [self.canvas.create_rectangle(0, 0, 0, 0, outline="") for _ in range(n)]
        show_labels = n <= 40
        self.value_texts = [self.canvas.create_text(0, 0, font=("Helvetica", 9), fill="#333")
                            for _ in range(n)] if show_labels else []
        self.index_texts = [self.canvas.create_text(0, 0, font=("Helvetica", 8), fill="#999")
                            for _ in range(n)] if show_labels else []
        self.redraw()

    def bar_color(self, i):
        # the pivot / key / current minimum stays yellow even while it is compared
        if i in self.special and self.highlight.get(i) in (None, "compare"):
            return COLORS["special"]
        if i in self.highlight:
            return COLORS[self.highlight[i]]
        if i in self.sorted_set:
            return COLORS["sorted"]
        if self.active and not (self.active[0] <= i <= self.active[1]):
            return COLORS["dim"]
        return COLORS["default"]

    def redraw(self):
        n = len(self.view)
        if n == 0 or len(self.rects) != n:
            return
        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 150)
        top, bottom = 24, (22 if self.index_texts else 8)
        left_margin = 12
        bar_w = (w - 2 * left_margin) / n
        gap = 2 if bar_w > 6 else 1
        lo, hi = min(self.view), max(self.view)
        span = (hi - lo) or 1
        usable = h - top - bottom - 8
        for i, v in enumerate(self.view):
            bar_h = 8 + usable * (v - lo) / span
            x0 = left_margin + i * bar_w
            y1 = h - bottom
            self.canvas.coords(self.rects[i], x0 + gap / 2, y1 - bar_h, x0 + bar_w - gap / 2, y1)
            self.canvas.itemconfig(self.rects[i], fill=self.bar_color(i))
            if self.value_texts:
                self.canvas.coords(self.value_texts[i], x0 + bar_w / 2, y1 - bar_h - 9)
                self.canvas.itemconfig(self.value_texts[i], text=str(v))
                self.canvas.coords(self.index_texts[i], x0 + bar_w / 2, y1 + 11)
                self.canvas.itemconfig(self.index_texts[i], text=str(i))
        self.draw_structure()

    def draw_structure(self):
        c = self.struct_canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w > 50 and h > 50:
            self.struct.draw(c, self.view, w, h, self)

    # ======================================================================
    def show_help(self):
        messagebox.showinfo("How to use", (
            "1. Choose an algorithm (left buttons or the Algorithm menu).\n"
            "2. Generate a random / sorted / reversed array of the chosen size,\n"
            "   or type your own numbers and press 'Use my array'.\n"
            "3. Choose a speed: Slow, Normal or Fast.\n"
            "4. Start / Pause the animation, or use Step / Back to move one operation at a time.\n\n"
            "The 'How it works' panel shows each algorithm's structure: pointers for the simple\n"
            "sorts, the recursion tree for Merge Sort, the partition and recursion depth for\n"
            "Quick Sort and the binary tree for Heap Sort.\n\n"
            "Colours: red = comparing, orange = swapping, purple = writing (shift / merge),\n"
            "yellow = pivot / key / current minimum, green = in final sorted position,\n"
            "grey = outside the sub-array currently being processed.\n\n"
            "The right panel highlights the pseudocode line being executed and the\n"
            "message box explains each step in plain English."))


if __name__ == "__main__":
    SortingVisualizer().mainloop()
