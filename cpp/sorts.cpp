// sorts.cpp
// Implementations of the six sorting algorithms (following CLRS / class notes).

#include "sorts.hpp"

#include <utility>   // std::swap

// ---------------------------------------------------------------------------
// 1) Insertion Sort       best O(n) (sorted)   avg/worst O(n^2) (reverse)
// Take A[i] as the "key" and shift larger elements of the sorted prefix
// A[0..i-1] one place right until the key's correct position is found.
// ---------------------------------------------------------------------------
void insertion_sort(std::vector<int>& A) {
    int n = (int)A.size();
    for (int i = 1; i < n; i++) {
        int key = A[i];
        int j = i - 1;
        while (j >= 0 && A[j] > key) {
            A[j + 1] = A[j];   // shift right
            j--;
        }
        A[j + 1] = key;        // insert key
    }
}

// ---------------------------------------------------------------------------
// 2) Bubble Sort          best O(n) (sorted)   avg/worst O(n^2)
// Repeatedly swap adjacent out-of-order pairs. After pass i the largest
// remaining element has "bubbled" to position n-1-i. If a full pass makes
// no swap, the array is already sorted and we stop early.
// ---------------------------------------------------------------------------
void bubble_sort(std::vector<int>& A) {
    int n = (int)A.size();
    for (int i = 0; i < n - 1; i++) {
        bool swapped = false;
        for (int j = 0; j < n - 1 - i; j++) {
            if (A[j] > A[j + 1]) {
                std::swap(A[j], A[j + 1]);
                swapped = true;
            }
        }
        if (!swapped) break;   // no swaps -> already sorted
    }
}

// ---------------------------------------------------------------------------
// 3) Selection Sort       O(n^2) in ALL cases (always scans the whole rest)
// For each position i, find the minimum of A[i..n-1] and swap it into A[i].
// ---------------------------------------------------------------------------
void selection_sort(std::vector<int>& A) {
    int n = (int)A.size();
    for (int i = 0; i < n - 1; i++) {
        int min_idx = i;
        for (int j = i + 1; j < n; j++) {
            if (A[j] < A[min_idx]) min_idx = j;
        }
        if (min_idx != i) std::swap(A[i], A[min_idx]);
    }
}

// ---------------------------------------------------------------------------
// 4) Merge Sort           O(n log n) in ALL cases, O(n) extra space
// Divide the array into two halves, sort each half recursively, then merge
// the two sorted halves. Recursion depth is only log2(n).
// ---------------------------------------------------------------------------
static void merge(std::vector<int>& A, int left, int mid, int right) {
    // Copy the two sorted halves into temporary arrays L and R
    std::vector<int> L(A.begin() + left, A.begin() + mid + 1);
    std::vector<int> R(A.begin() + mid + 1, A.begin() + right + 1);

    int i = 0, j = 0, k = left;
    while (i < (int)L.size() && j < (int)R.size()) {
        if (L[i] <= R[j]) A[k++] = L[i++];   // "<=" keeps it stable
        else              A[k++] = R[j++];
    }
    while (i < (int)L.size()) A[k++] = L[i++];   // copy leftovers
    while (j < (int)R.size()) A[k++] = R[j++];
}

static void merge_sort_rec(std::vector<int>& A, int left, int right) {
    if (left >= right) return;               // 0 or 1 element
    int mid = left + (right - left) / 2;
    merge_sort_rec(A, left, mid);
    merge_sort_rec(A, mid + 1, right);
    merge(A, left, mid, right);
}

void merge_sort(std::vector<int>& A) {
    if (!A.empty()) merge_sort_rec(A, 0, (int)A.size() - 1);
}

// ---------------------------------------------------------------------------
// 5) Quick Sort           avg O(n log n), worst O(n^2)
// Lomuto partition with the LAST element as pivot (as taught in class).
// On sorted / reverse-sorted input the pivot is always the max / min, so
// one side of the partition is empty: n levels of recursion and O(n^2) work.
// ---------------------------------------------------------------------------
static int partition(std::vector<int>& A, int low, int high) {
    int pivot = A[high];       // last element is the pivot
    int i = low - 1;           // end of the "<= pivot" region
    for (int j = low; j < high; j++) {
        if (A[j] <= pivot) {
            i++;
            std::swap(A[i], A[j]);
        }
    }
    std::swap(A[i + 1], A[high]);   // put pivot in its final place
    return i + 1;
}

static void quick_sort_rec(std::vector<int>& A, int low, int high) {
    if (low < high) {
        int p = partition(A, low, high);
        quick_sort_rec(A, low, p - 1);
        quick_sort_rec(A, p + 1, high);
    }
}

void quick_sort(std::vector<int>& A) {
    if (!A.empty()) quick_sort_rec(A, 0, (int)A.size() - 1);
}

// ---------------------------------------------------------------------------
// 6) Heap Sort            O(n log n) in ALL cases, O(1) extra space
// Build a max-heap, then repeatedly swap the root (maximum) to the end of
// the array, shrink the heap by one and restore the heap property.
// ---------------------------------------------------------------------------
static void max_heapify(std::vector<int>& A, int heap_size, int i) {
    int largest = i;
    int l = 2 * i + 1;   // left child  (0-based indexing)
    int r = 2 * i + 2;   // right child
    if (l < heap_size && A[l] > A[largest]) largest = l;
    if (r < heap_size && A[r] > A[largest]) largest = r;
    if (largest != i) {
        std::swap(A[i], A[largest]);
        max_heapify(A, heap_size, largest);   // depth at most log2(n)
    }
}

void heap_sort(std::vector<int>& A) {
    int n = (int)A.size();
    for (int i = n / 2 - 1; i >= 0; i--)   // build max-heap
        max_heapify(A, n, i);
    for (int end = n - 1; end > 0; end--) {
        std::swap(A[0], A[end]);           // move current max to the end
        max_heapify(A, end, 0);            // fix the heap of size 'end'
    }
}

// ---------------------------------------------------------------------------
// is_sorted: one linear pass, O(n)
// ---------------------------------------------------------------------------
bool is_sorted(const std::vector<int>& A) {
    for (size_t i = 1; i < A.size(); i++)
        if (A[i - 1] > A[i]) return false;
    return true;
}

const std::vector<SortAlgorithm>& all_algorithms() {
    static const std::vector<SortAlgorithm> algos = {
        {"Insertion", insertion_sort},
        {"Bubble",    bubble_sort},
        {"Selection", selection_sort},
        {"Merge",     merge_sort},
        {"Quick",     quick_sort},
        {"Heap",      heap_sort},
    };
    return algos;
}
