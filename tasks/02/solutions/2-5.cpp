#include <iostream>
#include <algorithm>

class Nums {
public:
    int A,B;
    int divider;

    void fill() {
        std::cin >> A >> B;
    }

    void GcdNoReq(int A, int B) {
        if (B > A) {
            std::swap(A,B);
        }

        for (int i = 1; i <= B; ++i) {
            if (A % i == 0 && B % i == 0) {
                divider = i;
            }
        }
        std::cout << divider;
    }

    void final() {
        GcdNoReq(A,B);
    }
};

int main() {
    Nums N;
    N.fill();
    N.final();
}