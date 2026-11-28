#include <algorithm>
#include <iostream>
#include <vector>

#define ios std::ios_base::sync_with_stdio(0), std::cin.tie(0), std::cout.tie(0)

int main() {
    ios;
    int x = 0;
    int y = 0;
    std::cin >> x >> y;
    int a = std::min(x, y);
    int b = std::max(x, y);
    while (true) {
        if (b == 0) {
            std::cout << a;
            break;
        }

        a = b % a;
        b -= (b / a) * a;
    }
}