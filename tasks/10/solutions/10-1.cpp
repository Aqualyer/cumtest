#include<iostream>
#include<vector>
#include<string>
#include<queue>
#include<stack>
#include<deque>
#include<math.h>
#include<algorithm>
#include<iomanip>
#include<tuple>
#include<set>
#include<map>
#include<ctime>
#include<time.h>
#include<bitset>
#include<list>
#include<random>
#include<unordered_map>
#include<unordered_set>
#include<cassert>

using namespace std;
const long double EPS = 0.0000001;

struct point {
    long long x, y;

    point(long long X, long long Y) : x(X), y(Y) {}

    point() : x(0), y(0) {}
};
point f;

struct Vector {
    long long x, y;

    Vector(point a, point b) : x(b.x - a.x), y(b.y - a.y) {}

    Vector(long long X, long long Y) : x(X), y(Y) {}

    Vector() : x(0), y(0) {}
};

ostream &operator<<(ostream &out, point &a) {
    out << a.x << " " << a.y;
    return out;
}

istream &operator>>(istream &in, point &a) {
    in >> a.x >> a.y;
    return in;
}

ostream &operator<<(ostream &out, Vector a) {
    out << a.x << " " << a.y;
    return out;
}

Vector operator*(Vector &a, int X) {
    return Vector(a.x * X, a.y * X);
}

long long dot_product(Vector a, Vector b) {
    return a.x * b.x + a.y * b.y;
}

long long cross_product(Vector a, Vector b) {
    return a.x * b.y - a.y * b.x;
}

long double angle(Vector a, Vector b) {
    return abs(atan2(cross_product(a, b), dot_product(a, b)));
}

int dist(point a, point b) {
    return sqrt((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y));
}

long double lenght(Vector a) {
    return sqrt(a.x * a.x + a.y * a.y);
}

Vector Norm_Vector(Vector a) {
    return {a.x / lenght(a), a.y / lenght(a)};
}

bool comp(point a, point b) {
    if (a.x == b.x) {
        return a.y < b.y;
    }
    return a.x < b.x;
}

bool comp2(point a, point b) {
    Vector A(f, a), B(f, b);
    return (cross_product(A, B) < 0);
}

int main() {
    ios_base::sync_with_stdio(0);
    cin.tie(0);
    cout.tie(0);
    int n;
    cin >> n;
    point tochka; cin >> tochka;
    vector<point> a(n);
    for (int i = 0; i<n; ++i) {
        cin >> a[i];
    }
    sort(a.begin(), a.end(), comp);
    f = a[0];
    sort(a.begin() + 1, a.end(), comp2);
    Vector v1(a[0], a[1]), v2(a[0], a[n-1]), v3(a[0], tochka);
    if (cross_product(v1, v3) <= 0 && cross_product(v2, v3) >= 0) {
        int l = 1, r = n-1;
        while (l+1 < r) {
            int m = (l+r)/2;
            Vector vm(a[0], a[m]);
            if (cross_product(vm, v3) >= 0) {
                r = m;
            } else {
                l = m;
            }
        }
        Vector v4(a[l], a[r]), v5(a[l], tochka);
        if (cross_product(v4, v5) <= 0) {
            cout << "YES\n";
            return 0;
        }
    }
    cout << "NO\n";
    return 0;
}