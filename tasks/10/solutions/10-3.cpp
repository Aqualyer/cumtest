#include <iostream>
#include <vector>

struct Point {
    int x, y;
};

int cross_product(const Point& a, const Point& b, const Point& c) {
    return (b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x);
}

bool isPointInsidePolygon(Point p, const std::vector<Point>& polygon) {
    int n = polygon.size();
    int cnt = 0;
    for (int i = 0; i < n; ++i) {
        Point a = polygon[i];
        Point b = polygon[(i + 1) % n];
        if (std::min(a.x, b.x) <= p.x && p.x <= std::max(a.x, b.x) && std::min(a.y, b.y) <= p.y && p.y <= std::max(a.y, b.y)) return true;
        if ((a.y > p.y) != (b.y > p.y)) {
            int x_intersection = a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y);
            if (x_intersection > p.x) {
                ++cnt;
            }
        }
    }
    return cnt % 2 == 1;
}

int main() {
    int n, px, py;
    std::cin >> n >> px >> py;
    std::vector<Point> polygon(n);
    for (int i = 0; i < n; ++i) std::cin >> polygon[i].x >> polygon[i].y;
    Point p;
    p.x = px;
    p.y = py;
    std::cout << (isPointInsidePolygon(p, polygon) ? "YES" : "NO");
}