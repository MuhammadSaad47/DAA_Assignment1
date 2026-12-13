// input_gen.hpp
// Generates the three input types used in the experiments.
// A FIXED seed is used so every run of the program produces identical data
// (results are reproducible).

#ifndef INPUT_GEN_HPP
#define INPUT_GEN_HPP

#include <random>
#include <string>
#include <vector>

inline std::vector<int> generate_input(const std::string& type, int n) {
    std::vector<int> A(n);
    if (type == "random") {
        std::mt19937 rng(42);                                   // fixed seed
        std::uniform_int_distribution<int> dist(0, 1000000);    // random integers
        for (int i = 0; i < n; i++) A[i] = dist(rng);
    } else if (type == "sorted") {
        for (int i = 0; i < n; i++) A[i] = i + 1;               // 1, 2, ..., n
    } else {                                                    // "reverse"
        for (int i = 0; i < n; i++) A[i] = n - i;               // n, n-1, ..., 1
    }
    return A;
}

#endif
