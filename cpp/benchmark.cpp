// benchmark.cpp  --  Task 2: measure empirical running time
//
// For every input type (random, sorted, reverse) and every size
// (100 ... 100000) we generate ONE base array. Every algorithm receives a
// fresh COPY of that same base array, and each experiment is run 3 times.
//
// Only the sorting call is timed (std::chrono::steady_clock). Copying,
// is_sorted verification, printing and file output are outside the timer.
//
// Each run executes in a separate child process (fork):
//   * alarm(300) kills the child after 5 minutes  -> recorded as "DNF"
//   * if the child crashes (e.g. stack overflow)  -> recorded as "CRASH"
// so one bad run can never stop the whole benchmark.
//
// Usage:  ./benchmark            full experiment (all 7 sizes)
//         ./benchmark --quick    sizes up to 10000 only (fast demo, ~5 s)

#include "input_gen.hpp"
#include "sorts.hpp"

#include <chrono>
#include <csignal>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>

const int RUNS = 3;
const int TIME_LIMIT_SEC = 300;   // 5 minutes

struct RunResult {
    std::string status;   // "OK", "DNF" or "CRASH"
    double ms = 0;        // time of this run in milliseconds
    bool sorted_ok = false;
    std::string detail;   // reason for a crash
};

long long sum_of(const std::vector<int>& A) {
    long long s = 0;
    for (int x : A) s += x;
    return s;
}

// Runs ONE timed sort of a copy of `base` inside a child process.
RunResult run_once(const SortAlgorithm& algo, const std::vector<int>& base) {
    int fd[2];
    if (pipe(fd) != 0) { perror("pipe"); exit(1); }

    pid_t pid = fork();
    if (pid == 0) {
        // ---------------- child process ----------------
        close(fd[0]);
        alarm(TIME_LIMIT_SEC);                 // kill me after 5 minutes

        std::vector<int> A = base;             // copy (NOT timed)

        auto start = std::chrono::steady_clock::now();
        algo.fn(A);                            // <-- the only timed part
        auto end = std::chrono::steady_clock::now();

        double ms = std::chrono::duration<double, std::milli>(end - start).count();

        // Verify (NOT timed): sorted order + same size + same sum of elements
        bool ok = is_sorted(A) && A.size() == base.size() && sum_of(A) == sum_of(base);

        if (write(fd[1], &ms, sizeof(ms)) < 0) _exit(2);   // send result to parent
        if (write(fd[1], &ok, sizeof(ok)) < 0) _exit(2);
        close(fd[1]);
        _exit(0);
    }

    // ---------------- parent process ----------------
    close(fd[1]);
    RunResult r;
    double ms = 0;
    bool ok = false;
    ssize_t got1 = read(fd[0], &ms, sizeof(ms));
    ssize_t got2 = read(fd[0], &ok, sizeof(ok));
    close(fd[0]);

    int status = 0;
    waitpid(pid, &status, 0);

    if (WIFSIGNALED(status)) {
        int sig = WTERMSIG(status);
        if (sig == SIGALRM) {
            r.status = "DNF";
        } else {
            r.status = "CRASH";
            r.detail = strsignal(sig);   // e.g. "Segmentation fault" (stack overflow)
        }
    } else if (got1 == sizeof(ms) && got2 == sizeof(ok)) {
        r.status = "OK";
        r.ms = ms;
        r.sorted_ok = ok;
    } else {
        r.status = "CRASH";
        r.detail = "no result";
    }
    return r;
}

int main(int argc, char* argv[]) {
    bool quick = (argc > 1 && std::string(argv[1]) == "--quick");

    std::vector<int> sizes = {100, 500, 1000, 5000, 10000, 50000, 100000};
    if (quick) sizes = {100, 500, 1000, 5000, 10000};
    std::vector<std::string> types = {"random", "sorted", "reverse"};

    std::string csv_path = quick ? "results/results_quick.csv" : "results/results.csv";
    std::ofstream csv(csv_path);
    if (!csv) { std::cerr << "Cannot open " << csv_path << " (run from project root)\n"; return 1; }
    csv << "input_type,size,algorithm,run1_ms,run2_ms,run3_ms,avg_ms,status,is_sorted\n";

    std::cout << std::fixed << std::setprecision(3);
    bool all_verified = true;

    for (const std::string& type : types) {
        std::cout << "\n=================== INPUT: " << type << " ===================\n";
        for (int n : sizes) {
            std::vector<int> base = generate_input(type, n);   // NOT timed

            for (const SortAlgorithm& algo : all_algorithms()) {
                std::vector<double> times;
                std::string status = "OK", detail;
                bool verified = true;

                for (int run = 0; run < RUNS; run++) {
                    RunResult r = run_once(algo, base);
                    if (r.status != "OK") {          // DNF or CRASH: stop repeating
                        status = r.status;
                        detail = r.detail;
                        break;
                    }
                    times.push_back(r.ms);
                    verified = verified && r.sorted_ok;
                }

                double avg = 0;
                for (double t : times) avg += t;
                if (!times.empty()) avg /= times.size();

                // console output
                std::cout << std::left << std::setw(8) << type << " n=" << std::setw(7) << n
                          << std::setw(10) << algo.name;
                if (status == "OK") {
                    std::cout << " avg = " << std::right << std::setw(12) << avg << " ms"
                              << "   is_sorted = " << (verified ? "true" : "FALSE") << "\n";
                } else {
                    std::cout << " " << status << (detail.empty() ? "" : " (" + detail + ")") << "\n";
                }
                if (status == "OK" && !verified) all_verified = false;

                // CSV row
                csv << type << "," << n << "," << algo.name;
                for (int k = 0; k < RUNS; k++) {
                    csv << ",";
                    if (k < (int)times.size()) csv << std::fixed << std::setprecision(4) << times[k];
                }
                csv << ",";
                if (status == "OK") csv << std::setprecision(4) << avg;
                csv << "," << status << (detail.empty() ? "" : " (" + detail + ")")
                    << "," << (status == "OK" ? (verified ? "true" : "false") : "") << "\n";
                csv.flush();
            }
        }
    }

    std::cout << "\nResults written to " << csv_path << "\n";
    std::cout << (all_verified ? "All finished runs verified with is_sorted = true\n"
                               : "WARNING: some run produced an unsorted array!\n");
    return all_verified ? 0 : 1;
}
