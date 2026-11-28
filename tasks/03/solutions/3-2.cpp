#include <algorithm>
#include <iostream>
#include <vector>
#include <queue>
#include <tuple>
#include <set>
#include <string>

using int2 = std::pair<int, int>;

class Graph {
public:

    int MAX;


    Graph(int amount, int max, bool oriented=false): vertices_amount_(amount), oriented_(oriented), MAX(max) {
        adjacent_list_.resize(amount + 1);
        visited_.resize(amount + 1);
        std::fill(visited_.begin(), visited_.end(), false);
        distance_.resize(amount + 1);
        std::fill(distance_.begin(), distance_.end(), MAX);
        previous_.resize(amount + 1);
        std::fill(previous_.begin(), previous_.end(), 0);
    }

    void AddV(int lhs, int rhs, int w) {
        adjacent_list_[lhs].push_back({rhs, w});
        if (!oriented_) {
            adjacent_list_[rhs].push_back({lhs, w});
        }
    }

    void dijkstra(int start) {
        previous_[start] = 0;
        distance_[start] = 0;
        for (int i = 1; i <= vertices_amount_; ++i) {
            int min_dist = MAX;
            int min_vert;
            for (int j = 1; j <= vertices_amount_; ++j) {
                if (!visited_[j] && distance_[j] < min_dist) {
                    min_dist = distance_[j];
                    min_vert = j;
                }
            }
            visited_[min_vert] = true;
            for (const auto& [vert, wei] : adjacent_list_[min_vert]) {
                if (distance_[vert] > distance_[min_vert] + wei) {
                    distance_[vert] = distance_[min_vert] + wei;
                    previous_[vert] = min_vert;
                }
            }
        }

    }

    void fast_dijkstra(int start) {
        std::set<int2> current_vert;
        previous_[start] = 0;
        distance_[start] = 0;
        current_vert.insert({distance_[start], start});
        while (!current_vert.empty()) {
            int v = current_vert.begin()->second;
            current_vert.erase(current_vert.begin());
            for (auto& [vert, wei] : adjacent_list_[v]) {
                if (distance_[vert] > distance_[v] + wei)  {
                    current_vert.erase({distance_[vert], vert});
                    distance_[vert] = distance_[v] + wei;
                    previous_[vert] = v;
                    current_vert.insert({distance_[vert], vert});
                }
            }
        }
    }

    void reset() {
        std::fill(visited_.begin(), visited_.end(), false);
        std::fill(distance_.begin(), distance_.end(), MAX);
        std::fill(previous_.begin(), previous_.end(), 0);
    }

    std::vector<int> distance_;
    std::vector<int> previous_;
    std::vector<bool> visited_;
    std::vector<std::vector<std::pair<int, int>>> adjacent_list_;
    int vertices_amount_;
    bool oriented_;
};

bool cmp(const int2& lhs, const int2& rhs) {
    return lhs.first <= rhs.first;
}

int common(const std::string& first, const std::string& other) {
    int i = 0;
    while (i < first.size() && i < other.size() && first[i] == other[i]) {
        ++i;
    }
    return i;
}

int slice_max(const std::vector<int>& v, int start, int end) {
    int res = 0;
    for (int i = start; i <= end; ++i) {
        res = std::max(res, v[i]);
    }
    return res;
}

void cout_slice(const std::string& s, int end) {
    for(int i = 0; (i < end && i < s.size()); ++i) {
        std::cout << s[i]  << std::endl;
    }
}


int main() {
    int inf = 10e7;
    int n;
    std::cin >> n;
    std::vector<std::string> files(n);
    Graph g(n, inf, true);
    for (int i = 0; i < n; ++i) {
        std::cin >> files[i];
    }
    for (int i = 1; i <= n; ++i) {
        if (i == 1) {
            g.AddV(1, n, 1);
        } else {
            g.AddV(i, i - 1, 1);
        }
        if (i == n) {
            g.AddV(n, 1, 1);
        } else {
            g.AddV(i, i + 1, 1);
        }
    }
    std::vector<std::vector<int>> prefixes(n, std::vector<int>(n));
    for (int i = 0; i <n; ++i) {
        prefixes[i][i] = files[i].size();
        for (int j = i + 1; j < n; ++j) {
            prefixes[j][i] = prefixes[i][j] = common(files[i], files[j]);
        }
    }
    for (int i = 0; i < n; ++i) {
        for (int j = i + 1; j < n; ++j) {
            int max_pref = slice_max(prefixes[j], i, j - 1);
            if (max_pref < prefixes[j][j]) {
                g.AddV(i + 1, j + 1, max_pref + 2);
            }
            max_pref = slice_max(prefixes[i], j, n - 1);
            max_pref = std::max(max_pref, slice_max(prefixes[i], 0, i - 1));
            if (max_pref < prefixes[i][i]) {
                g.AddV(j + 1, i + 1, max_pref + 2);
            }
        }
    }
    int m;
    std::cin >> m;
    std::vector<int> query(m + 1);
    query[0] = 1;
    for (int i = 1; i <= m; ++i) {
        std::cin >> query[i];
    }
    for (int i = 1; i <= m; ++i) {
        g.fast_dijkstra(query[i - 1]);
        std::cout << g.distance_[query[i]] << std::endl;
        if (g.distance_[query[i]] == 0) {
            continue;
        }
        std::vector<int> route;
        for (int v = query[i]; v != 0; v = g.previous_[v]) {
            route.push_back(v);
        }
        std::reverse (route.begin(), route.end());
        for (int j = 1; j < route.size(); ++j) {
            if (g.distance_[route[j]] - g.distance_[route[j - 1]] == 1) {
                if (route[j] == route[j - 1] + 1 || (route[j - 1] == n && route[j] == 1)) {
                    std::cout << "down" << std::endl;
                } else {
                    std::cout << "up" << std::endl;
                }
            } else {
                std::cout << "Alt" << std::endl;
                cout_slice(files[route[j] - 1], g.distance_[route[j]] - g.distance_[route[j - 1]] - 1);
            }
        }
        g.reset();
    }
    return 0;
}
