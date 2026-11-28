#include <iostream>
#include <vector>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <memory>
#include <cstdint>
#include <algorithm>
#include <iomanip>
#define ll long long
using namespace std;

class Point {
public:
    Point operator-(const Point& other) const {
        return Point{x-other.x, y-other.y};
    }
    bool operator==(const Point& other) const {
        if (other.x == x && other.y == y) {
            return true;
        } return false;
    }
    double x, y;
};

double cross(Point p1, Point p2) {
    return p1.x * p2.y - p1.y * p2.x;
}

bool on_segment(Point p, Point a, Point b) {
    if (cross(b-a, p-a) != 0) return false;
    return (p.x >= min(a.x,b.x) && p.x <= max(a.x,b.x) && p.y >= min(a.y,b.y) && p.y <= max(a.y,b.y));
}


int main() {
    int n;
    double x, y;
    cin >> n >> x >> y;
    Point p{x, y};
    vector<Point> polygon;
    for (int i = 0; i < n; i++) {
        Point p_;
        cin >> p_.x >> p_.y;
        polygon.push_back(p_);
    }
    bool inside = false;
    for (int i = 0; i < n; i++) {
        Point a = polygon[i];
        Point b = polygon[(i + 1) % n];
        /*if (on_segment(p,a,b)) {
            inside = true;
            break;
        }*/
        if ((a.y > p.y) != (b.y > p.y)) {
            double inter = a.x + (b.x - a.x) * (p.y - a.y) / (b.y - a.y);
            if (inter >= p.x) {
                inside = true;
            }
        }
    }
    inside == true ? cout << "YES" << endl : cout << "NO" << endl;
    return 0;
}