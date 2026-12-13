// demo.cpp  --  produces the output needed for the report screenshots:
//   Part 1: a small unsorted array and its sorted output for every algorithm
//   Part 2: a large array (n = 100000): first & last 10 elements before/after
//   Part 3: is_sorted result for every algorithm on every input type
//
// Usage:  ./demo                 run the demo
//         ./demo 9 4 7 1 3       sort YOUR OWN array with all six algorithms

#include "input_gen.hpp"
#include "sorts.hpp"

#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

void print_all(const std::vector<int>& A) {
    std::cout << "[";
    for (size_t i = 0; i < A.size(); i++) std::cout << A[i] << (i + 1 < A.size() ? ", " : "");
    std::cout << "]\n";
}

void print_first_last(const std::vector<int>& A, int k = 10) {
    std::cout << "first " << k << ": [";
    for (int i = 0; i < k; i++) std::cout << A[i] << (i + 1 < k ? ", " : "");
    std::cout << "]\n            last " << k << ":  [";
    for (int i = (int)A.size() - k; i < (int)A.size(); i++)
        std::cout << A[i] << (i + 1 < (int)A.size() ? ", " : "");
    std::cout << "]\n";
}

const char* tf(bool b) { return b ? "True" : "False"; }

int main(int argc, char* argv[]) {
    // ---------- custom array from the command line ----------
    if (argc > 1) {
        std::vector<int> user;
        for (int i = 1; i < argc; i++) user.push_back(std::stoi(argv[i]));
        std::cout << "Your input : "; print_all(user);
        for (const auto& algo : all_algorithms()) {
            std::vector<int> A = user;
            algo.fn(A);
            std::cout << std::left << std::setw(10) << algo.name << ": ";
            print_all(A);
            std::cout << "            is_sorted = " << tf(is_sorted(A)) << "\n";
        }
        return 0;
    }

    // ---------- Part 1: small array ----------
    std::cout << "================ PART 1: SMALL ARRAY (n = 20) ================\n";
    std::vector<int> small = generate_input("random", 20);
    for (int& x : small) x %= 100;   // keep the numbers short for display
    std::cout << "Unsorted input : "; print_all(small);
    for (const auto& algo : all_algorithms()) {
        std::vector<int> A = small;
        algo.fn(A);
        std::cout << std::left << std::setw(15) << (algo.name + " Sort") << ": ";
        print_all(A);
    }

    // ---------- Part 2: large array ----------
    const int N = 100000;
    std::cout << "\n========== PART 2: LARGE RANDOM ARRAY (n = " << N << ") ==========\n";
    std::vector<int> big = generate_input("random", N);
    std::cout << "Unsorted    "; print_first_last(big);
    for (const auto& algo : all_algorithms()) {
        std::vector<int> A = big;
        algo.fn(A);
        std::cout << std::left << std::setw(10) << algo.name << "  "; print_first_last(A);
    }

    // ---------- Part 3: is_sorted for every algorithm ----------
    std::cout << "\n=========== PART 3: is_sorted() OUTPUT (n = 10000) ===========\n";
    for (const auto& algo : all_algorithms()) {
        for (std::string type : {"random", "sorted", "reverse"}) {
            std::vector<int> A = generate_input(type, 10000);
            algo.fn(A);
            std::cout << std::left << std::setw(10) << algo.name << " on " << std::setw(8) << type
                      << " ->  is_sorted(A) = " << tf(is_sorted(A)) << "\n";
        }
    }
    return 0;
}
