# Build the C++ programs:   make
# Remove binaries:          make clean
CXX      = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra

all: benchmark demo

benchmark: cpp/benchmark.cpp cpp/sorts.cpp cpp/sorts.hpp cpp/input_gen.hpp
	$(CXX) $(CXXFLAGS) cpp/benchmark.cpp cpp/sorts.cpp -o benchmark

demo: cpp/demo.cpp cpp/sorts.cpp cpp/sorts.hpp cpp/input_gen.hpp
	$(CXX) $(CXXFLAGS) cpp/demo.cpp cpp/sorts.cpp -o demo

clean:
	rm -f benchmark demo

.PHONY: all clean
