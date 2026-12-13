"""structure_views.py - the "How it works" picture shown under the bars in the GUI.

The bars show WHAT the array looks like. These views show HOW each algorithm
thinks, using the `state` dict that every Step carries (see sorting_steps.py):

  Insertion / Bubble / Selection -> ArrayPointerView
        array cells with pointers (i, j, min), the key lifted out above an
        empty slot, and brackets marking the sorted / unsorted parts.
  Merge Sort -> MergeTreeView
        the recursion tree, aligned with the array: splitting goes DOWN,
        merging goes UP; while merging, L[i] and R[j] are compared and the
        winner is written into the parent at position k.
  Quick Sort -> QuickView
        the partition of A[low..high] into "<= pivot" | "> pivot" | "not
        checked yet", with pointers i and j, plus a recursion tree whose
        height shows the recursion depth (tall staircase = worst case).
  Heap Sort -> HeapTreeView
        the array drawn as a binary tree (children of i are 2i+1, 2i+2)
        and the array strip split into "heap" | "sorted".

Every view has the same three methods:
  reset(A)                     start again with array A
  apply(step, A)               update the view's model after a step
  draw(canvas, A, w, h, app)   draw everything (app = the GUI, for colours)
"""
import math
import tkinter as tk

# Colours shared with the bar view (gui_visualizer.py imports these)
COLORS = {
    "default": "#5b8def",   # not yet in final place
    "compare": "#e5484d",   # red    - being compared
    "swap":    "#f76b15",   # orange - being swapped
    "write":   "#8e4ec6",   # purple - value written (shift / insert / merge)
    "special": "#f5c400",   # yellow - pivot / key / current minimum
    "sorted":  "#30a46c",   # green  - in its FINAL position
    "dim":     "#d5dbe3",   # grey   - outside the current sub-array
}
# Lighter tints used for array cells
TINT = {
    "cell": "#dfe9fb", "cell_line": "#9db8e6",
    "sorted": "#cdeed8", "sorted_line": "#30a46c",
    "dim": "#f0f2f5", "dim_line": "#d5dbe3", "dim_text": "#a6aeb9",
    "left": "#cfe0ff", "left_line": "#5b8def",      # quick sort: <= pivot
    "right": "#ffdcc7", "right_line": "#f76b15",    # quick sort: >  pivot
    "empty": "#ffffff", "text": "#1c2024", "muted": "#6b7480", "edge": "#b8c2cf",
}
WHITE = "#ffffff"


# ----------------------------------------------------------------------------
# small drawing helpers
# ----------------------------------------------------------------------------
def font(size, bold=False):
    return ("Helvetica", int(size), "bold" if bold else "normal")


def cell_font(cw):
    """Font size that fits a cell of width cw (0 = too small for text)."""
    return 0 if cw < 13 else max(7, min(14, int(cw * 0.4)))


def caption(c, text, w, y=8):
    c.create_text(12, y, text=text, anchor="nw", font=font(10), fill=TINT["muted"], width=w - 24)


def box(c, x0, y0, x1, y1, fill, outline, text=None, fs=10, tcolor=None, width=1, dash=None):
    c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=width, dash=dash)
    if text is not None and text != "" and fs:
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=str(text), font=font(fs, True),
                      fill=tcolor or TINT["text"])


def pointer(c, x, y, label, color=TINT["text"], length=24):
    """Upward arrow whose tip touches y (the bottom of a cell), label underneath."""
    c.create_line(x, y + length, x, y + 3, arrow=tk.LAST, width=2, fill=color, arrowshape=(8, 9, 4))
    c.create_text(x, y + length + 12, text=label, font=font(11, True), fill=color)


def bracket(c, x0, x1, y, label, color):
    """A ⎵-shaped bracket under cells x0..x1 with a label."""
    if x1 - x0 < 4:
        return
    c.create_line(x0, y - 7, x0, y, x1, y, x1, y - 7, fill=color, width=2)
    c.create_text((x0 + x1) / 2, y + 10, text=label, font=font(9, True), fill=color)


def legend_row(c, x, y, items):
    """items = [(fill, outline, text), ...] drawn left to right."""
    for fill, outline, text in items:
        c.create_rectangle(x, y, x + 13, y + 13, fill=fill, outline=outline)
        t = c.create_text(x + 18, y + 7, text=text, anchor="w", font=font(9), fill=TINT["muted"])
        x = c.bbox(t)[2] + 14


def cell_style(app, k):
    """(fill, outline, text colour) for array cell k, from the GUI's highlight state."""
    hl = app.highlight.get(k)
    if k in app.special and hl in (None, "compare"):
        return COLORS["special"], "#c9a000", TINT["text"]
    if hl:
        return COLORS[hl], COLORS[hl], WHITE
    if k in app.sorted_set:
        return TINT["sorted"], TINT["sorted_line"], TINT["text"]
    return TINT["cell"], TINT["cell_line"], TINT["text"]


class View:
    def reset(self, A):
        self.state = {}

    def apply(self, step, A):
        if step.state:
            self.state = step.state

    def draw(self, c, A, w, h, app):
        pass


# ============================================================================
# Insertion / Bubble / Selection: array cells + pointers
# ============================================================================
class ArrayPointerView(View):
    CAPTIONS = {
        "Insertion Sort": "The key is lifted out of the array. Larger values in the sorted part shift one place "
                          "right into the empty slot, until the key can drop into the gap.",
        "Bubble Sort": "j walks along the unsorted part comparing neighbours A[j] and A[j+1]; a bigger value "
                       "keeps moving right until it reaches the final (green) part.",
        "Selection Sort": "j scans the unsorted part to find the minimum; at the end of the round the minimum "
                          "is swapped into position i, which becomes final.",
    }

    def __init__(self, name):
        self.name = name

    def draw(self, c, A, w, h, app):
        n = len(A)
        if not n:
            return
        st = self.state
        caption(c, self.CAPTIONS[self.name], w)

        cw = min(64, (w - 48) / n)
        ch = max(20, min(cw, 52))
        xs = (w - cw * n) / 2
        y0 = max(150, h * 0.46 - ch / 2)
        fs = cell_font(cw)
        cx = lambda k: xs + (k + 0.5) * cw
        hole = st.get("hole")

        # headline above the array
        if self.name == "Insertion Sort" and st.get("i") is not None:
            head = f"Inserting A[{st['i']}] into the sorted part"
        elif self.name == "Bubble Sort" and st.get("i") is not None:
            head = f"Pass {st['i'] + 1}"
        elif self.name == "Selection Sort" and st.get("i") is not None:
            head = f"Round {st['i'] + 1}: find the minimum of A[{st['i']}..{n - 1}]"
        else:
            head = ""
        c.create_text(w / 2, 56, text=head, font=font(13, True), fill=TINT["text"])

        # cells
        for k, v in enumerate(A):
            x0, x1 = xs + k * cw + 2, xs + (k + 1) * cw - 2
            if k == hole:
                box(c, x0, y0, x1, y0 + ch, TINT["empty"], TINT["muted"], dash=(4, 3))
            else:
                fill, outline, tc = cell_style(app, k)
                box(c, x0, y0, x1, y0 + ch, fill, outline, v, fs, tc)
            if cw >= 14:
                c.create_text(cx(k), y0 + ch + 9, text=str(k), font=font(8), fill=TINT["muted"])

        # insertion sort: the key floats above the empty slot
        if self.name == "Insertion Sort" and st.get("key") is not None and hole is not None:
            ky1 = y0 - 18
            ky0 = ky1 - ch
            box(c, cx(hole) - cw / 2 + 2, ky0, cx(hole) + cw / 2 - 2, ky1,
                COLORS["special"], "#c9a000", st["key"], fs)
            c.create_text(cx(hole), ky0 - 9, text="key", font=font(10, True), fill=TINT["text"])
            c.create_line(cx(hole), ky1, cx(hole), y0 - 3, arrow=tk.LAST, dash=(3, 2), fill="#c9a000", width=2)

        # pointers
        ptrs = {}

        def add(label, idx):
            if idx is not None and 0 <= idx < n:
                ptrs.setdefault(idx, []).append(label)

        if self.name == "Insertion Sort":
            add("j", st.get("j"))
        elif self.name == "Bubble Sort" and st.get("j") is not None:
            add("j", st["j"]); add("j+1", st["j"] + 1)
        elif self.name == "Selection Sort":
            add("i", st.get("i")); add("j", st.get("j")); add("min", st.get("min"))
        yp = y0 + ch + 16
        for idx, labels in ptrs.items():
            pointer(c, cx(idx), yp, ", ".join(labels))

        # brackets: which part is sorted / unsorted
        yb = yp + 70
        left = lambda k: xs + k * cw + 2
        right = lambda k: xs + (k + 1) * cw - 2
        green, grey = COLORS["sorted"], TINT["muted"]
        if self.name == "Insertion Sort":
            se, i = st.get("sorted_end"), st.get("i")
            if se is not None and se >= 0:
                bracket(c, left(0), right(se), yb, "sorted part (so far)", green)
            if i is not None and i + 1 < n and se is not None and se < n - 1:
                bracket(c, left(i + 1), right(n - 1), yb, "not inserted yet", grey)
        elif self.name == "Bubble Sort":
            sf = st.get("sorted_from")
            if sf is not None and sf < n:
                bracket(c, left(sf), right(n - 1), yb, "final (largest values)", green)
            if sf is not None and sf > 0:
                bracket(c, left(0), right(sf - 1), yb, "still unsorted", grey)
        elif self.name == "Selection Sort":
            se = st.get("sorted_end")
            if se is not None and se >= 0:
                bracket(c, left(0), right(se), yb, "final (smallest values)", green)
            if se is not None and se + 1 < n:
                bracket(c, left(se + 1), right(n - 1), yb, "unsorted: search for the minimum here", grey)


# ============================================================================
# Merge Sort: recursion tree (split down, merge up)
# ============================================================================
class MergeTreeView(View):
    def reset(self, A):
        self.state = {}
        self.n = len(A)
        self.levels = math.ceil(math.log2(self.n)) + 1 if self.n > 1 else 1
        self.focus = None
        # node key (l, r) -> depth, parent, values shown, state, merge output
        self.nodes = {}
        if self.n:
            self.nodes[(0, self.n - 1)] = dict(depth=0, parent=None, vals=A[:], out=None,
                                               state="leaf" if self.n == 1 else "unsorted")

    def apply(self, step, A):
        s = step.state or {}
        op = s.get("op")
        if op is None:
            return
        self.state = s
        if op == "done":
            self.focus = None
            return
        l, m, r = s["l"], s["m"], s["r"]
        node = self.nodes[(l, r)]
        self.focus = (l, r)
        if op == "split":
            node["state"] = "split"                 # its values move down to the children
            for a, b in ((l, m), (m + 1, r)):
                self.nodes[(a, b)] = dict(depth=s["depth"] + 1, parent=(l, r), vals=A[a:b + 1], out=None,
                                          state="leaf" if a == b else "unsorted")
        elif op == "merge":
            node["state"] = "merging"
            node["out"] = [None] * (r - l + 1)
            self.nodes[(l, m)]["state"] = "source"
            self.nodes[(m + 1, r)]["state"] = "source"
        elif op == "write":
            node["out"][s["k"] - 1 - l] = step.value
        elif op == "merged":
            node.update(state="sorted", vals=A[l:r + 1], out=None)
            self.nodes[(l, m)]["state"] = "used"     # its values moved up to the parent
            self.nodes[(m + 1, r)]["state"] = "used"

    def draw(self, c, A, w, h, app):
        if not self.n:
            return
        caption(c, "Recursion tree, lined up with the array.  ↓ split each part into two halves until single "
                   "elements remain (1 element = sorted).  ↑ merge two sorted halves into their parent.", w)
        st = self.state
        margin, top = 16, 52
        cw = (w - 2 * margin) / self.n
        rowh = min(80, (h - top - 10) / self.levels)
        ch = max(12, min(40, rowh * 0.55))
        fs = cell_font(cw) if ch >= 15 else 0
        pad = min(5, cw * 0.15)
        x_of = lambda k: margin + k * cw

        def node_box(key):
            l, r = key
            y0 = top + self.nodes[key]["depth"] * rowh
            return x_of(l) + pad, y0, x_of(r + 1) - pad, y0 + ch

        # level labels
        for d in range(self.levels):
            c.create_text(4, top + d * rowh + ch / 2, text=str(d), anchor="w", font=font(8), fill=TINT["edge"])

        # edges parent -> child
        for key, nd in self.nodes.items():
            if nd["parent"] is None:
                continue
            px0, _, px1, py1 = node_box(nd["parent"])
            x0, y0, x1, _ = node_box(key)
            parent_state = self.nodes[nd["parent"]]["state"]
            if parent_state == "merging" and nd["state"] == "source":
                color, arrow, width = COLORS["write"], tk.FIRST, 2          # values flow UP
            elif nd["parent"] == self.focus and st.get("op") == "split":
                color, arrow, width = COLORS["default"], tk.LAST, 2         # array splits DOWN
            else:
                color, arrow, width = TINT["edge"], tk.NONE, 1
            c.create_line((px0 + px1) / 2, py1, (x0 + x1) / 2, y0, fill=color, width=width, arrow=arrow,
                          arrowshape=(9, 10, 4))

        # nodes
        for key, nd in self.nodes.items():
            l, r = key
            x0, y0, x1, y1 = node_box(key)
            state = nd["state"]
            is_left = key[1] == st.get("m") and key[0] == st.get("l")
            ptr = (st.get("i") if is_left else st.get("j")) if state == "source" else None
            for idx in range(l, r + 1):
                pos = idx - l
                cx0 = x_of(idx) + (pad if idx == l else 1)
                cx1 = x_of(idx + 1) - (pad if idx == r else 1)
                text, dash, tc = nd["vals"][pos], None, TINT["text"]
                fill, outline = TINT["cell"], TINT["cell_line"]          # unsorted
                if state in ("leaf", "sorted"):
                    fill, outline = TINT["sorted"], TINT["sorted_line"]
                elif state in ("split", "used"):                       # values live elsewhere now
                    fill, outline, tc = TINT["dim"], TINT["dim_line"], TINT["dim_text"]
                elif state == "merging":
                    val = nd["out"][pos]
                    if val is None:
                        fill, outline, text, dash = TINT["empty"], TINT["muted"], "", (3, 2)
                    elif st.get("op") == "write" and idx == st["k"] - 1:
                        fill, outline, text, tc = COLORS["write"], COLORS["write"], val, WHITE
                    else:
                        fill, outline, text = TINT["sorted"], TINT["sorted_line"], val
                elif state == "source":
                    if pos < ptr:                                       # already taken
                        fill, outline, tc = TINT["dim"], TINT["dim_line"], TINT["dim_text"]
                    elif pos == ptr and st.get("op") == "cmp":
                        fill, outline, tc = COLORS["compare"], COLORS["compare"], WHITE
                    else:
                        fill, outline = TINT["sorted"], TINT["sorted_line"]
                box(c, cx0, y0, cx1, y1, fill, outline, text, fs, tc, dash=dash)

            if key == self.focus:
                c.create_rectangle(x0 - 3, y0 - 3, x1 + 3, y1 + 3, outline=COLORS["special"], width=3)
            # pointer labels above cells
            if state == "source" and ptr is not None and ptr <= r - l:
                name = "L[i]" if is_left else "R[j]"
                c.create_text(x_of(l + ptr) + cw / 2, y0 - 9, text=name, font=font(9, True), fill=COLORS["compare"])
            if state == "merging" and st.get("k") is not None and st["k"] <= r:
                c.create_text(x_of(st["k"]) + cw / 2, y0 - 9, text="k", font=font(9, True), fill=COLORS["write"])

        legend_row(c, 12, h - 20, [
            (TINT["cell"], TINT["cell_line"], "unsorted part"),
            (TINT["sorted"], TINT["sorted_line"], "sorted part"),
            (TINT["dim"], TINT["dim_line"], "values moved to children / parent"),
            (COLORS["compare"], COLORS["compare"], "L[i] vs R[j]"),
            (COLORS["write"], COLORS["write"], "written to A[k]"),
            (WHITE, COLORS["special"], "current call"),
        ])


# ============================================================================
# Quick Sort: partition regions + recursion tree
# ============================================================================
class QuickView(View):
    def reset(self, A):
        self.state = {}
        self.calls = []        # one entry per quick_sort call: low, high, depth, p (pivot's final index)
        self.maxdepth = 0

    def apply(self, step, A):
        s = step.state or {}
        op = s.get("op")
        if op is None:
            return
        self.state = s
        if op == "call":
            self.calls.append(dict(low=s["low"], high=s["high"], depth=s["depth"], p=None))
        elif op == "single":
            self.calls.append(dict(low=s["low"], high=s["high"], depth=s["depth"], p=s["low"]))
        elif op == "placed":
            for call in reversed(self.calls):
                if (call["low"], call["high"]) == (s["low"], s["high"]) and call["p"] is None:
                    call["p"] = s["p"]
                    break
        if "depth" in s:
            self.maxdepth = max(self.maxdepth, s["depth"])

    def draw(self, c, A, w, h, app):
        n = len(A)
        if not n:
            return
        st = self.state
        op = st.get("op")
        caption(c, "Partition A[low..high] around the pivot (the LAST element): values <= pivot end up on "
                   "its left, values > pivot on its right. Then both sides are sorted the same way.", w)
        cw = min(56, (w - 48) / n)
        xs = (w - cw * n) / 2
        ch = max(18, min(cw, 44))
        fs = cell_font(cw)
        cx = lambda k: xs + (k + 0.5) * cw
        y0 = 64
        partitioning = op in ("call", "pivot", "cmp", "swap", "place", "placed")
        low, high, i = st.get("low"), st.get("high"), st.get("i")
        done_to, p = st.get("done_to"), st.get("p")
        placed = op in ("place", "placed")

        if partitioning:
            c.create_text(w / 2, y0 - 14, font=font(12, True), fill=TINT["text"],
                          text=f"partition(A, {low}, {high})   pivot = {A[p] if placed else A[high]}")

        for k, v in enumerate(A):
            x0, x1 = xs + k * cw + 2, xs + (k + 1) * cw - 2
            tc, width = TINT["text"], 1
            if k in app.sorted_set and not (placed and k == p):
                fill, outline = TINT["sorted"], TINT["sorted_line"]
            elif partitioning and low <= k <= high:
                if (placed and k == p) or (not placed and k == high):
                    fill, outline = COLORS["special"], "#c9a000"                 # pivot
                elif k <= i:
                    fill, outline = TINT["left"], TINT["left_line"]              # <= pivot
                elif k <= done_to:
                    fill, outline = TINT["right"], TINT["right_line"]            # > pivot
                else:
                    fill, outline = TINT["empty"], TINT["muted"]                 # not checked yet
            else:
                fill, outline, tc = TINT["dim"], TINT["dim_line"], TINT["dim_text"]
            hl = app.highlight.get(k)
            if hl in ("compare", "swap"):
                outline, width = COLORS[hl], 3
            box(c, x0, y0, x1, y0 + ch, fill, outline, v, fs, tc, width=width)
            if cw >= 14:
                c.create_text(cx(k), y0 + ch + 9, text=str(k), font=font(8), fill=TINT["muted"])

        # pointers i and j
        yp = y0 + ch + 16
        if partitioning and op not in ("placed",):
            ptrs = {}
            if i is not None:
                ptrs.setdefault(i, []).append("i")
            if st.get("j") is not None:
                ptrs.setdefault(st["j"], []).append("j")
            for idx, labels in ptrs.items():
                pointer(c, max(10, cx(idx)), yp, ", ".join(labels))
        legend_row(c, 12, yp + 54, [
            (TINT["left"], TINT["left_line"], "<= pivot"),
            (TINT["right"], TINT["right_line"], "> pivot"),
            (TINT["empty"], TINT["muted"], "not checked yet"),
            (COLORS["special"], "#c9a000", "pivot"),
            (TINT["sorted"], TINT["sorted_line"], "final position"),
        ])

        # recursion tree: one row per recursion depth, aligned with the array
        ty = yp + 82
        c.create_line(12, ty - 8, w - 12, ty - 8, fill=TINT["dim_line"])
        c.create_text(12, ty, anchor="nw", font=font(10, True), fill=TINT["text"],
                      text=f"Recursion tree - depth reached: {self.maxdepth}   "
                           f"(balanced splits ≈ log2(n) = {math.log2(n):.1f};  sorted input → n-1 = {n - 1})")
        rows_top = ty + 22
        rowh = min(30, (h - rows_top - 6) / (self.maxdepth + 1))
        bh = max(2, rowh - 3)
        tfs = cell_font(cw) if bh >= 15 else 0
        current = None
        if partitioning:
            for call in reversed(self.calls):
                if (call["low"], call["high"]) == (low, high):
                    current = call
                    break
        for call in self.calls:
            ry = rows_top + call["depth"] * rowh
            for k in range(call["low"], call["high"] + 1):
                x0, x1 = xs + k * cw + 1, xs + (k + 1) * cw - 1
                if call["p"] == k:
                    box(c, x0, ry, x1, ry + bh, COLORS["sorted"], COLORS["sorted"], A[k], tfs, WHITE)
                else:
                    box(c, x0, ry, x1, ry + bh, TINT["cell"], TINT["cell_line"])
            if call is current:
                c.create_rectangle(xs + call["low"] * cw - 1, ry - 2, xs + (call["high"] + 1) * cw + 1, ry + bh + 2,
                                   outline=COLORS["special"], width=3)


# ============================================================================
# Heap Sort: binary tree + array strip
# ============================================================================
class HeapTreeView(View):
    def reset(self, A):
        self.state = {"size": len(A), "phase": 1, "node": None}

    def draw(self, c, A, w, h, app):
        n = len(A)
        if not n:
            return
        st = self.state
        size, phase = st.get("size", n), st.get("phase", 1)
        if phase == 1:
            text = ("Phase 1 - build a max-heap: the array IS a tree (children of A[i] are A[2i+1] and A[2i+2]). "
                    "Sift values down, from the last parent up to the root, until every parent >= its children.")
        else:
            text = (f"Phase 2 - the root is the maximum: swap it to the end of the heap (it becomes final), "
                    f"shrink the heap, then sift the new root down.   Heap size = {size}.")
        caption(c, text, w)

        margin, top, strip_h = 16, 50, 78
        W = w - 2 * margin
        D = int(math.log2(n))                                   # depth of the last node
        rowh = min(80, (h - top - strip_h - 10) / (D + 1))
        R = max(5, min(21, rowh * 0.34, W / 2 ** D / 2 - 2))
        fs = max(7, min(13, int(R * 0.75))) if R >= 9 else 0

        def pos(k):
            d = int(math.log2(k + 1))
            slot = k - (2 ** d - 1)
            return margin + (slot + 0.5) * W / 2 ** d, top + R + d * rowh

        def colours(k):
            hl = app.highlight.get(k)
            if hl:
                return COLORS[hl], COLORS[hl], WHITE
            if k >= size or k in app.sorted_set:
                return TINT["sorted"], TINT["sorted_line"], TINT["text"]
            return COLORS["default"], "#3f6fd1", WHITE

        # edges (dashed once the child has left the heap)
        for k in range(1, n):
            (x, y), (px, py) = pos(k), pos((k - 1) // 2)
            if k < size:
                c.create_line(px, py, x, y, fill="#8c96a3", width=2)
            else:
                c.create_line(px, py, x, y, fill="#e1e5ea", width=1, dash=(3, 3))
        # nodes
        for k, v in enumerate(A):
            x, y = pos(k)
            fill, outline, tc = colours(k)
            if k == st.get("node") and k < size:
                c.create_oval(x - R - 5, y - R - 5, x + R + 5, y + R + 5, outline=COLORS["special"], width=3)
            c.create_oval(x - R, y - R, x + R, y + R, fill=fill, outline=outline, width=2)
            if fs:
                c.create_text(x, y, text=str(v), font=font(fs, True), fill=tc)
            if R >= 12:
                c.create_text(x + R + 1, y - R + 1, text=str(k), anchor="sw", font=font(8), fill=TINT["muted"])

        # array strip with the heap | sorted divider
        cw = min(46, W / n)
        xs = (w - cw * n) / 2
        ys = h - strip_h + 22
        chh = max(16, min(30, cw))
        sfs = cell_font(cw)
        for k, v in enumerate(A):
            fill, outline, tc = colours(k)
            box(c, xs + k * cw + 1, ys, xs + (k + 1) * cw - 1, ys + chh, fill, outline, v, sfs, tc)
            if cw >= 14:
                c.create_text(xs + (k + 0.5) * cw, ys + chh + 8, text=str(k), font=font(8), fill=TINT["muted"])
        if size > 0:
            c.create_text(xs + size * cw / 2, ys - 10, text=f"heap  A[0..{size - 1}]", font=font(9, True),
                          fill="#3f6fd1")
        if size < n:
            c.create_text(xs + (size + n) * cw / 2, ys - 10, text="sorted", font=font(9, True),
                          fill=COLORS["sorted"])
            if size > 0:
                xd = xs + size * cw
                c.create_line(xd, ys - 6, xd, ys + chh + 6, fill=TINT["text"], width=2)


def make_view(algorithm_name):
    if algorithm_name == "Merge Sort":
        return MergeTreeView()
    if algorithm_name == "Quick Sort":
        return QuickView()
    if algorithm_name == "Heap Sort":
        return HeapTreeView()
    return ArrayPointerView(algorithm_name)
