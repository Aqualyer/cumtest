#include <bits/stdc++.h>
using namespace std;
int main () {
    int a;
    cin >> a;
    int b;
    cin >> b;
    while( a * b > 0) {
        if (a > b) {
            a = a - b;
        } else {
            b = b - a;
        }
    }
    if (a > 0) {
        cout << a << endl;
    }
    else {
        cout << b << endl;
    }
}