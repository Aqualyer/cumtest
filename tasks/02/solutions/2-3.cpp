#include <iomanip>
#include <iostream>
#include <vector>
#include <algorithm>
#include <cmath>

int main() {
    long long a, b;
    std::cin >> a >> b;
    if (a < b) {
        std::swap(a, b);
    }
    long long ost = b, tmp;
    while (ost != 0) {
        tmp = ost;
        ost = a%b;
        a = b;
        b = tmp;
    }
    std::cout << b;
    return 0;
}