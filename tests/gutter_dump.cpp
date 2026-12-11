// Prints the soups lifelib/soup/hashsoup.h makes, one per line as "x,y x,y ...",
// for seeds <prefix>0 .. <prefix><n-1>. Used by tests/gutter_check.py.
// Build from the repo top level: c++ -std=c++11 -O1 -w -I . tests/gutter_dump.cpp
#include "lifelib/soup/hashsoup.h"
#include <iostream>
#include <cstdlib>

int main(int argc, char** argv) {
    if (argc < 4) { std::cerr << "usage: gutter_dump <symmetry> <seed prefix> <n>" << std::endl; return 1; }
    int n = std::atoi(argv[3]);
    for (int i = 0; i < n; i++) {
        apg::bitworld bw = apg::hashsoup(std::string(argv[2]) + std::to_string(i), argv[1])[0];
        for (auto c : bw.getcells()) { std::cout << c.first << "," << c.second << " "; }
        std::cout << "\n";
    }
    return 0;
}
