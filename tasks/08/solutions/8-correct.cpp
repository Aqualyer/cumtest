#include <cstdint>
#include <deque>
#include <iostream>
#include <climits>
#include <vector>

constexpr size_t INF = SIZE_MAX;

int main() {
    size_t n = 0;
    size_t m = 0;

    std::cin >> n >> m;

    std::vector<std::vector<size_t>> g(n + 1);

    for (size_t i = 0; i < m; ++i) {
        size_t begin = 0;
        size_t end = 0;

        std::cin >> begin >> end;

        g[begin].push_back(end);
        g[end].push_back(begin);
    }

    size_t s = 0;
    size_t t = 0;
    std::cin >> s >> t;

    std::vector dist_from_s(n + 1, INF);
    dist_from_s[s] = 0;

    std::vector dist_from_t(n + 1, INF);
    dist_from_t[t] = 0;

    std::deque<size_t> q;
    q.push_back(s);

    while (!q.empty()) {
        const size_t current = q.front();
        q.pop_front();

        for (const size_t to : g[current]) {
            if (dist_from_s[to] == INF) {
                dist_from_s[to] = dist_from_s[current] + 1;

                q.push_back(to);
            }
        }
    }

    q.clear();
    q.push_back(t);

    while (!q.empty()) {
        const size_t current = q.front();
        q.pop_front();

        for (const size_t to : g[current]) {
            if (dist_from_t[to] == INF) {
                dist_from_t[to] = dist_from_t[current] + 1;

                q.push_back(to);
            }
        }
    }

    size_t ans = 0;
    for (size_t i = 1; i <= n; ++i) {
        for (const size_t j : g[i]) {
            if (i < j) {
                if (dist_from_s[i] + 1 + dist_from_t[j] == dist_from_s[t] ||
                    dist_from_s[j] + 1 + dist_from_t[i] == dist_from_s[t]) {
                    ++ans;
                }
            }
        }
    }

    std::cout << m - ans << '\n';
}