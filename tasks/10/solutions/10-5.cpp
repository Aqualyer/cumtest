#include <iostream>
#include <vector>
#include <cmath>

using namespace std;

struct Point {
    int x;
    int y;
    Point(int x = 0, int y = 0) : x(x), y(y) {}
};

const double EPS = 1e-9;

int main() {
    int n, px, py;
    cin >> n >> px >> py;
    
    vector<Point> plg(n);
    for (int i = 0; i < n; i++) {
        cin >> plg[i].x >> plg[i].y;
    }
    
    Point p(px, py);
    bool is_inside_plg = false;
    
    for (int i = 0, j = n - 1; i < n; j = i++) {
        Point& p1 = plg[i];
        Point& p2 = plg[j];
    
    	if (p1.y == p.y && p2.y == p.y &&
           min(p1.x, p2.x) <= p.x && p.x <= max(p1.x, p2.x)) {
           cout << "YES";
           return 0;
        }
        
        if ((p1.y < p.y && p2.y >= p.y) || (p2.y < p.y && p1.y >= p.y)) {
            double x_intersect = p1.x + (double)(p.y - p1.y) * (p2.x - p1.x) / (p2.y - p1.y);
            
            if (fabs(x_intersect - p.x) < EPS) {
                cout << "YES";
                return 0;
            }
            
            if (x_intersect > p.x) {
                is_inside_plg = !is_inside_plg;
            }
        }
    }
    
    cout << (is_inside_plg ? "YES" : "NO");
    
    return 0;
}