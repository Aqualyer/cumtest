#include <iostream>
#include <vector>

struct Dot {
    double x = 0;
    double y = 0;
};

struct Line {
    double kx = 0;
    double ky = 0;
    double k0 = 0;
};

Line MakeLine(const Dot &d1, const Dot &d2) {
    Line l;
    l.kx = d1.y - d2.y;
    l.ky = d2.x - d1.x;
    l.k0 = -(l.kx * d1.x + l.ky * d1.y);
    return l;
}

Dot Intersection(const Line &l1, const Line &l2) {
    double det = l1.kx * l2.ky - l2.kx * l1.ky;
    double x = (l1.ky * l2.k0 - l2.ky * l1.k0) / det;
    double y = (l2.kx * l1.k0 - l1.kx * l2.k0) / det;
    return {x, y};
}

size_t Cnt_Intersection(const Dot &d1, const Dot &d2, const Dot &dot) {
    Line l1 = MakeLine(d1, d2);
    Line l2 = MakeLine(dot, Dot{0, dot.y});
    if (l1.kx * l2.ky == l1.ky * l2.kx) {
        return 0;
    }
    Dot intersection = Intersection(l1, l2);
    if (intersection.x < dot.x && intersection.x <= std::max(d1.x, d2.x) &&
        std::min(d1.x, d2.x) < intersection.x) {
        return 1;
    }
    return 0;
}

bool IsBelongToSegment(const Dot &d1, const Dot &d2, const Dot &d) {
    Line l = MakeLine(d1, d2);
    if (d1.x == d2.x) {
        if (std::min(d1.y, d2.y) <= d.y && std::max(d1.y, d2.y) >= d.y) {
            return true;
        }
        return false;
    }
    if (d1.y == d2.y) {
        if (std::min(d1.x, d2.x) <= d.x && std::max(d1.x, d2.x) >= d.x) {
            return true;
        }
        return false;
    }
    if (l.kx * d.x + l.ky * d.y + l.k0 == 0 && (std::min(d1.x, d2.x) <= d.x && std::max(d1.x, d2.x) >= d.x)) {
        return true;
    };
    return false;
}

int main() {
    size_t n;
    Dot dot;
    std::cin >> n;
    std::cin >> dot.x >> dot.y;
    std::vector<Dot> polygon;
    for (size_t i = 0; i < n; ++i) {
        Dot d;
        std::cin >> d.x >> d.y;
        if (d.x == dot.x && d.y == dot.y) {
            std::cout << "YES" << std::endl;
            return 0;
        }
        polygon.push_back(d);
    }
    size_t sum = 0;
    for (size_t i = 0; i < polygon.size() - 1; ++i) {
        if (IsBelongToSegment(polygon[i], polygon[i + 1], dot)) {
            std::cout << "YES" << std::endl;
            return 0;
        }
        sum += Cnt_Intersection(polygon[i], polygon[i + 1], dot);
    }
    if (IsBelongToSegment(polygon[n - 1], polygon[0], dot)) {
        std::cout << "YES" << std::endl;
        return 0;
    }
    sum += Cnt_Intersection(polygon[n - 1], polygon[0], dot);
    if (sum % 2 == 0) {
        std::cout << "NO" << std::endl;
    } else {
        std::cout << "YES" << std::endl;
    }
    return 0;
}