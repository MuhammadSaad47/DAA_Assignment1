// sorts.hpp
// Declarations of the six comparison-based sorting algorithms and is_sorted.
// Every algorithm sorts the vector IN PLACE in ascending order.
// No built-in sorting function (std::sort, std::stable_sort, ...) is used anywhere.

#ifndef SORTS_HPP
#define SORTS_HPP

#include <string>
#include <vector>

void insertion_sort(std::vector<int>& A);
void bubble_sort(std::vector<int>& A);
void selection_sort(std::vector<int>& A);
void merge_sort(std::vector<int>& A);
void quick_sort(std::vector<int>& A);   // Lomuto partition, LAST element as pivot
void heap_sort(std::vector<int>& A);

// Returns true if A[0] <= A[1] <= ... <= A[n-1]
bool is_sorted(const std::vector<int>& A);

// A small table so the benchmark and demo can loop over all algorithms.
struct SortAlgorithm {
    std::string name;
    void (*fn)(std::vector<int>&);
};

const std::vector<SortAlgorithm>& all_algorithms();

#endif
