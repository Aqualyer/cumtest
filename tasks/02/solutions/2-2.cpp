#include <cstddef>
#include <ios>
#include <iostream>
#include <iterator>
#include <ostream>
#include <queue>
#include <string>
#include <unordered_map>
#include <utility>
#include <algorithm>
#include <vector>
#include <cmath>
#include <iomanip>
#include <unordered_set>
#include <cstdlib> 
#include <ctime>
using namespace std;

long long evkl(long long a, long long b) {
    long long a1 = min(a, b);
    long long b1 = max(a, b);
    while (b1!=0) {
        long long ost = b1%a1;
        a1 = b1;
        b1 = ost;
    }
    return a1;
}



int main() {
    long long a, b;
    cin >> a>>b;
    cout << evkl(a, b);
   
    return 0;
}