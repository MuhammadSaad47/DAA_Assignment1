"""sorting_steps.py - the six algorithms written as Python GENERATORS for the GUI.

The logic is exactly the same as the C++ versions in cpp/sorts.cpp.
The only difference: whenever the algorithm does something interesting it
`yield`s a Step describing it. The GUI collects these steps and plays them
back as an animation (it never runs the sorting logic itself).

Step kinds:
    compare  - two elements are being compared             (red)
    swap     - two elements are swapped                     (orange)
    write    - a value is written into a slot               (purple)
               (Insertion-sort shift, Merge-sort merge)
    insert   - Insertion sort puts the held key back        (purple)
    special  - pivot (Quick), current minimum (Selection)   (yellow, stays on)
    sorted   - element(s) reached their FINAL position      (green)
    range    - the sub-array currently being worked on      (others are dimmed)
    info     - just a message (e.g. "Building the max-heap")

Every Step also carries a plain-English message, the pseudocode line number
(highlighted by the GUI) and a small `state` dict with the algorithm's
variables at that moment (i, j, key, pivot, heap size, recursion depth ...).
The GUI's structure views (structure_views.py) draw pictures from `state`.
"""
from collections import namedtuple

Step = namedtuple("Step", "kind indices message line value state", defaults=(None, None))


# --------------------------------------------------------------------------
# Pseudocode shown in the GUI (line numbers are referenced by each Step)
# --------------------------------------------------------------------------
PSEUDOCODE = {
    "Insertion Sort": [
        "for i = 1 to n-1:",
        "    key = A[i]",
        "    j = i - 1",
        "    while j >= 0 and A[j] > key:",
        "        A[j+1] = A[j]        # shift right",
        "        j = j - 1",
        "    A[j+1] = key             # insert key",
    ],
    "Bubble Sort": [
        "for i = 0 to n-2:",
        "    swapped = false",
        "    for j = 0 to n-2-i:",
        "        if A[j] > A[j+1]:",
        "            swap(A[j], A[j+1]); swapped = true",
        "    if not swapped: break    # already sorted",
    ],
    "Selection Sort": [
        "for i = 0 to n-2:",
        "    min = i",
        "    for j = i+1 to n-1:",
        "        if A[j] < A[min]:",
        "            min = j",
        "    swap(A[i], A[min])       # A[i] is final",
    ],
    "Merge Sort": [
        "merge_sort(A, l, r):",
        "    if l >= r: return",
        "    m = (l + r) / 2",
        "    merge_sort(A, l, m)",
        "    merge_sort(A, m+1, r)",
        "    merge(A, l, m, r)",
        "merge(A, l, m, r):",
        "    L = A[l..m],  R = A[m+1..r]",
        "    while L and R not empty:",
        "        A[k++] = smaller of L[i], R[j]",
        "    copy the leftovers of L or R",
    ],
    "Quick Sort": [
        "quick_sort(A, low, high):",
        "    if low < high:",
        "        p = partition(A, low, high)",
        "        quick_sort(A, low, p-1)",
        "        quick_sort(A, p+1, high)",
        "partition(A, low, high):",
        "    pivot = A[high]          # LAST element",
        "    i = low - 1",
        "    for j = low to high-1:",
        "        if A[j] <= pivot:",
        "            i++; swap(A[i], A[j])",
        "    swap(A[i+1], A[high]); return i+1",
    ],
    "Heap Sort": [
        "heap_sort(A):",
        "    for i = n/2-1 down to 0:  # build heap",
        "        max_heapify(A, n, i)",
        "    for end = n-1 down to 1:",
        "        swap(A[0], A[end])    # max to end",
        "        max_heapify(A, end, 0)",
        "max_heapify(A, size, i):",
        "    largest = i; l = 2i+1; r = 2i+2",
        "    if l < size and A[l] > A[largest]:",
        "        largest = l",
        "    if r < size and A[r] > A[largest]:",
        "        largest = r",
        "    if largest != i:",
        "        swap(A[i], A[largest])",
        "        max_heapify(A, size, largest)",
    ],
}

INFO = {
    "Insertion Sort": dict(best="O(n)", avg="O(n²)", worst="O(n²)", space="O(1)", stable="Yes",
                           idea="Builds a sorted part on the left. Each new element (the key) "
                                "is shifted left until it reaches its correct place."),
    "Bubble Sort": dict(best="O(n)", avg="O(n²)", worst="O(n²)", space="O(1)", stable="Yes",
                        idea="Swaps neighbours that are out of order. After each pass the largest "
                             "remaining element 'bubbles' to the end. Stops early if no swaps."),
    "Selection Sort": dict(best="O(n²)", avg="O(n²)", worst="O(n²)", space="O(1)", stable="No",
                           idea="Finds the minimum of the unsorted part and swaps it to the front. "
                                "Always scans the whole rest, so input order does not matter."),
    "Merge Sort": dict(best="O(n log n)", avg="O(n log n)", worst="O(n log n)", space="O(n)", stable="Yes",
                       idea="Divide and conquer: split in half, sort both halves recursively, "
                            "then merge the two sorted halves."),
    "Quick Sort": dict(best="O(n log n)", avg="O(n log n)", worst="O(n²)", space="O(log n) .. O(n)",
                       stable="No",
                       idea="Pick the LAST element as pivot, put smaller elements to its left and "
                            "larger to its right, then sort both sides. Sorted input = worst case."),
    "Heap Sort": dict(best="O(n log n)", avg="O(n log n)", worst="O(n log n)", space="O(1)", stable="No",
                      idea="Turn the array into a max-heap, then repeatedly move the root "
                           "(the maximum) to the end and repair the heap."),
}


# --------------------------------------------------------------------------
# 1) Insertion Sort
#    state: i, j, key (value held aside), hole (empty slot), sorted_end
# --------------------------------------------------------------------------
def insertion_sort(A):
    n = len(A)
    for i in range(1, n):
        key = A[i]
        yield Step("special", (i,), f"Key = A[{i}] = {key}. Lift it out of the array; slot {i} is now empty. "
                                    f"A[0..{i-1}] is the sorted part.", 2, key,
                   state=dict(i=i, j=i - 1, key=key, hole=i, sorted_end=i - 1))
        j = i - 1
        while j >= 0:
            bigger = A[j] > key
            yield Step("compare", (j,), f"Is A[{j}] = {A[j]} > key = {key}?  "
                                        + ("Yes, so it must move right." if bigger else "No, so the key belongs right after it."),
                       4, state=dict(i=i, j=j, key=key, hole=j + 1, sorted_end=i - 1))
            if bigger:
                A[j + 1] = A[j]
                yield Step("write", (j + 1,), f"Shift {A[j]} one place right into the empty slot {j+1}. "
                                              f"The empty slot moves to index {j}.", 5, A[j],
                           state=dict(i=i, j=j - 1, key=key, hole=j, sorted_end=i - 1))
                j -= 1
            else:
                break
        A[j + 1] = key
        yield Step("insert", (j + 1,), f"Drop key {key} into the empty slot {j+1}. A[0..{i}] is now sorted.", 7, key,
                   state=dict(i=i, j=j, key=None, hole=None, sorted_end=i))
    yield Step("sorted", tuple(range(n)), "Done: every element has been inserted.", 1,
               state=dict(sorted_end=n - 1))


# --------------------------------------------------------------------------
# 2) Bubble Sort
#    state: i (pass), j, sorted_from (first index of the final part)
# --------------------------------------------------------------------------
def bubble_sort(A):
    n = len(A)
    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            st = dict(i=i, j=j, sorted_from=n - i)
            yield Step("compare", (j, j + 1), f"Pass {i+1}: compare neighbours A[{j}] = {A[j]} and A[{j+1}] = {A[j+1]}.",
                       4, state=st)
            if A[j] > A[j + 1]:
                A[j], A[j + 1] = A[j + 1], A[j]
                swapped = True
                yield Step("swap", (j, j + 1), f"{A[j+1]} > {A[j]}, so swap them (the bigger one moves right).", 5, state=st)
        yield Step("sorted", (n - 1 - i,), f"Pass {i+1} done: the largest remaining value {A[n-1-i]} "
                                           f"has bubbled to index {n-1-i}.", 3,
                   state=dict(i=i, j=None, sorted_from=n - 1 - i))
        if not swapped:
            yield Step("sorted", tuple(range(n - 1 - i)),
                       "No swaps in this pass, so the array is already sorted: stop early.", 6,
                       state=dict(i=i, j=None, sorted_from=0))
            return
    yield Step("sorted", (0,), "Done.", 1, state=dict(sorted_from=0))


# --------------------------------------------------------------------------
# 3) Selection Sort
#    state: i, j, min (index of current minimum), sorted_end
# --------------------------------------------------------------------------
def selection_sort(A):
    n = len(A)
    for i in range(n - 1):
        min_idx = i
        yield Step("special", (i,), f"Find the minimum of A[{i}..{n-1}]. Start with min = A[{i}] = {A[i]}.", 2,
                   state=dict(i=i, j=None, min=i, sorted_end=i - 1))
        for j in range(i + 1, n):
            yield Step("compare", (j, min_idx), f"Is A[{j}] = {A[j]} < current min {A[min_idx]}?", 4,
                       state=dict(i=i, j=j, min=min_idx, sorted_end=i - 1))
            if A[j] < A[min_idx]:
                min_idx = j
                yield Step("special", (j,), f"Yes: new minimum is A[{j}] = {A[j]}.", 5,
                           state=dict(i=i, j=j, min=min_idx, sorted_end=i - 1))
        A[i], A[min_idx] = A[min_idx], A[i]
        yield Step("swap", (i, min_idx), f"Swap the minimum {A[i]} into position {i}.", 6,
                   state=dict(i=i, j=None, min=i, sorted_end=i - 1))
        yield Step("sorted", (i,), f"A[{i}] = {A[i]} is in its final place.", 6,
                   state=dict(i=i, j=None, min=None, sorted_end=i))
    yield Step("sorted", (n - 1,), "Done.", 1, state=dict(sorted_end=n - 1))


# --------------------------------------------------------------------------
# 4) Merge Sort
#    state: op (split / merge / cmp / write / merged), l, m, r, depth,
#           i, j (next unused position in L and R), k (next output position)
# --------------------------------------------------------------------------
def merge_sort(A):
    def sort(l, r, depth):
        if l >= r:                     # 0 or 1 element: already sorted
            return
        m = (l + r) // 2
        yield Step("range", (l, r), f"Split A[{l}..{r}] into left half A[{l}..{m}] and right half A[{m+1}..{r}].", 3,
                   state=dict(op="split", l=l, m=m, r=r, depth=depth))
        yield from sort(l, m, depth + 1)
        yield from sort(m + 1, r, depth + 1)
        yield from merge(l, m, r, depth)

    def merge(l, m, r, depth):
        L, R = A[l:m + 1], A[m + 1:r + 1]
        base = dict(l=l, m=m, r=r, depth=depth)
        yield Step("range", (l, r), f"Both halves are sorted: L = {L}, R = {R}. Merge them into A[{l}..{r}].", 6,
                   state=dict(base, op="merge", i=0, j=0, k=l))
        i = j = 0
        k = l
        while i < len(L) and j < len(R):
            yield Step("compare", (k,), f"Compare L[{i}] = {L[i]} with R[{j}] = {R[j]}: the smaller one goes to A[{k}].",
                       9, state=dict(base, op="cmp", i=i, j=j, k=k))
            if L[i] <= R[j]:
                A[k] = L[i]; i += 1; src = "L"
            else:
                A[k] = R[j]; j += 1; src = "R"
            yield Step("write", (k,), f"Take {A[k]} from {src} and write it to A[{k}].", 10, A[k],
                       state=dict(base, op="write", i=i, j=j, k=k + 1))
            k += 1
        while i < len(L):
            A[k] = L[i]; i += 1
            yield Step("write", (k,), f"R is used up: copy leftover {A[k]} from L to A[{k}].", 11, A[k],
                       state=dict(base, op="write", i=i, j=j, k=k + 1))
            k += 1
        while j < len(R):
            A[k] = R[j]; j += 1
            yield Step("write", (k,), f"L is used up: copy leftover {A[k]} from R to A[{k}].", 11, A[k],
                       state=dict(base, op="write", i=i, j=j, k=k + 1))
            k += 1
        yield Step("info", (), f"Merged: A[{l}..{r}] = {A[l:r+1]} is sorted. It goes back up the tree.", 6,
                   state=dict(base, op="merged"))

    yield from sort(0, len(A) - 1, 0)
    yield Step("sorted", tuple(range(len(A))), "Done: the whole array is merged.", 1, state=dict(op="done"))


# --------------------------------------------------------------------------
# 5) Quick Sort - Lomuto partition, LAST element as pivot
#    state: op, low, high, depth, i (end of the <= pivot part), j (element
#           being checked), done_to (last element already classified), p
# --------------------------------------------------------------------------
def quick_sort(A):
    def sort(low, high, depth):
        if low < high:
            yield Step("range", (low, high), f"quick_sort(A, {low}, {high}) at recursion depth {depth}.", 2,
                       state=dict(op="call", low=low, high=high, depth=depth, i=low - 1, j=None, done_to=low - 1))
            p = yield from partition(low, high, depth)
            yield from sort(low, p - 1, depth + 1)
            yield from sort(p + 1, high, depth + 1)
        elif low == high:
            yield Step("sorted", (low,), f"quick_sort(A, {low}, {high}): a single element is already in place.", 2,
                       state=dict(op="single", low=low, high=high, depth=depth))

    def partition(low, high, depth):
        pivot = A[high]
        base = dict(low=low, high=high, depth=depth)
        yield Step("special", (high,), f"Pivot = last element A[{high}] = {pivot}. Start with i = {low-1}: "
                                       f"the '<= pivot' part is still empty.", 7,
                   state=dict(base, op="pivot", i=low - 1, j=None, done_to=low - 1))
        i = low - 1
        for j in range(low, high):
            small = A[j] <= pivot
            yield Step("compare", (j, high), f"Is A[{j}] = {A[j]} <= pivot {pivot}?  "
                                             + ("Yes." if small else "No: it stays in the '> pivot' part."),
                       10, state=dict(base, op="cmp", i=i, j=j, done_to=j - 1 if small else j))
            if small:
                i += 1
                A[i], A[j] = A[j], A[i]
                yield Step("swap", (i, j), f"i becomes {i}. Swap A[{i}] and A[{j}], so {A[i]} joins the '<= pivot' part.",
                           11, state=dict(base, op="swap", i=i, j=j, done_to=j))
        A[i + 1], A[high] = A[high], A[i + 1]
        yield Step("swap", (i + 1, high), f"All checked. Put pivot {pivot} between the two parts: "
                                          f"swap A[{i+1}] and A[{high}].", 12,
                   state=dict(base, op="place", i=i, j=None, done_to=high, p=i + 1))
        yield Step("sorted", (i + 1,), f"Pivot {pivot} is in its final position {i+1}. Next: sort the left part "
                                       f"A[{low}..{i}] and the right part A[{i+2}..{high}].", 12,
                   state=dict(base, op="placed", i=i, j=None, done_to=high, p=i + 1))
        return i + 1

    yield from sort(0, len(A) - 1, 0)
    yield Step("sorted", tuple(range(len(A))), "Done.", 1, state=dict(op="done"))


# --------------------------------------------------------------------------
# 6) Heap Sort
#    state: size (heap size), node (root of the sift-down), phase (1 = build, 2 = extract)
# --------------------------------------------------------------------------
def heap_sort(A):
    n = len(A)

    def max_heapify(size, i, phase):
        st = dict(size=size, node=i, phase=phase)
        largest = i
        l, r = 2 * i + 1, 2 * i + 2
        if l < size:
            yield Step("compare", (l, largest), f"Left child A[{l}] = {A[l]} vs A[{largest}] = {A[largest]}.", 9, state=st)
            if A[l] > A[largest]:
                largest = l
        if r < size:
            yield Step("compare", (r, largest), f"Right child A[{r}] = {A[r]} vs A[{largest}] = {A[largest]}.", 11, state=st)
            if A[r] > A[largest]:
                largest = r
        if largest != i:
            A[i], A[largest] = A[largest], A[i]
            yield Step("swap", (i, largest), f"Child {A[i]} is bigger than parent {A[largest]}: swap them. "
                                             f"Keep sifting {A[largest]} down from index {largest}.", 14, state=st)
            yield from max_heapify(size, largest, phase)
        elif l < size:
            yield Step("info", (i,), f"A[{i}] = {A[i]} is >= its children: the heap property holds here.", 13, state=st)

    yield Step("info", (), "Phase 1: build a max-heap (every parent >= its children), "
                           "starting from the last parent and moving up to the root.", 2,
               state=dict(size=n, node=None, phase=1))
    for i in range(n // 2 - 1, -1, -1):
        yield Step("info", (i,), f"Heapify the subtree rooted at index {i} (value {A[i]}).", 3,
                   state=dict(size=n, node=i, phase=1))
        yield from max_heapify(n, i, 1)
    yield Step("info", (), f"Phase 2: the max-heap is built, so the largest value {A[0] if A else ''} is at the root. "
                           f"Now repeatedly move the root to the end.", 4,
               state=dict(size=n, node=None, phase=2))
    for end in range(n - 1, 0, -1):
        A[0], A[end] = A[end], A[0]
        yield Step("swap", (0, end), f"Swap the root (maximum) {A[end]} with the last heap element A[{end}].", 5,
                   state=dict(size=end + 1, node=0, phase=2))
        yield Step("sorted", (end,), f"{A[end]} is in its final place. The heap shrinks to size {end}; "
                                     f"sift the new root down.", 5,
                   state=dict(size=end, node=0, phase=2))
        yield from max_heapify(end, 0, 2)
    yield Step("sorted", (0,), "Done.", 1, state=dict(size=0, node=None, phase=2))


ALGORITHMS = {
    "Insertion Sort": insertion_sort,
    "Bubble Sort": bubble_sort,
    "Selection Sort": selection_sort,
    "Merge Sort": merge_sort,
    "Quick Sort": quick_sort,
    "Heap Sort": heap_sort,
}


def is_sorted(A):
    return all(A[i - 1] <= A[i] for i in range(1, len(A)))


def apply_step(A, step):
    """Apply a step to the GUI's copy of the array (only swap/write change it)."""
    if step.kind == "swap":
        i, j = step.indices
        A[i], A[j] = A[j], A[i]
    elif step.kind in ("write", "insert"):
        A[step.indices[0]] = step.value


if __name__ == "__main__":
    # Self-test: every generator must really sort, and replaying its steps
    # (what the GUI does) must reproduce exactly the same sorted array.
    import random
    from collections import Counter
    for name, fn in ALGORITHMS.items():
        for trial in range(300):
            data = [random.randint(-50, 50) for _ in range(random.randint(0, 40))]
            work = data[:]
            steps = list(fn(work))
            replay = data[:]
            for s in steps:
                apply_step(replay, s)
            assert is_sorted(work) and Counter(work) == Counter(data), name
            assert replay == work, name + " replay mismatch"
    print("All 6 step-generators sort correctly and replay correctly (300 random arrays each).")
