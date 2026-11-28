#include <vector>
#include <algorithm>
#include <iostream>
#include <queue>
#include <cmath>

struct Edge {
    int from;
    int to;
    int id;
};

// struct Cell {
//     int x;
//     int y;
// };


class Graph {
private:
    std::vector<Edge> g_;
    std::vector<int> d_;
    std::vector<int> p_;

public:
    Graph(int n, int m) : g_(), d_(n, -1), p_(n) {
    }

    void addDoubleEdge(int u, int v, int id) {
        if (u == v) {
            return;
        }

        g_.push_back({u, v, id});
        g_.push_back({v, u, id});
    }

    void bfs(int s) {
        std::queue<int> q;
        q.push(s);

        d_[s] = 0;
        while (!q.empty()) {
            int now = q.front();
            q.pop();

            for (Edge& e : g_) {
                if (e.from == now) {
                    int to = e.to;
                    int id = e.id;

                    if (d_[to] == -1) {
                        q.push(to);
                        d_[to] = d_[now] + 1;
                        p_[to] = now;
                    }
                }
                
            }
        }
    }

    std::vector<Edge> getEdges() const {
        return g_;
    }

    std::vector<int> getDistance() const {
        return d_;
    }

    void printEdges() {
        for (Edge& e : g_) {
            std::cout << e.from << ' ' << e.to << '\n';
        }
    }
    // void dfs(int now, int parent_edge  = -1) {
    //     v_[now] = true;
    //     tin_[now] = low_[now] = timer_++;
    //     has_e_[now] = (now == e_);

    //     for (const auto& e : g_[now]) {
    //         int to = e.to;
    //         int id = e.id;

    //         if (id == parent_edge) {
    //             continue;
    //         }

    //         if (v_[to]) {
    //             low_[now] = std::min(low_[now], tin_[to]);
    //         } else {
    //             dfs(to, id);
    //             low_[now] = std::min(low_[now], low_[to]);

    //             if (has_e_[to] && low_[to] >= tin_[now] && now != s_ && now != e_) {
    //                 answer_[now] = true;
    //             }

    //             has_e_[now] = has_e_[now] || has_e_[to];
    //         }
    //     }
    // }

    // std::vector<int> getAnswer() const {
    //     std::vector<int> result;
    //     for (int v = 0; v < static_cast<int>(g_.size()); ++v) {
    //         if (answer_[v]) {
    //             result.push_back(v);
    //         }
    //     }
    //     return result;
    // }

    // void dfs(int now) {
    //     v_[now] = true;
    //     for (const auto& e : g_[now]) {
    //         int to = e.to;
    //         if (!v_[to]) {
    //             dfs(to);
    //         }
    //     }
    // }

};


int main() {
    int n = 0;
    int m = 0;
    std::cin >> n >> m;

    Graph gs(n, m);

    int u = 0;
    int v = 0;
    for (int i = 0; i < m; ++i) {
        std::cin >> u >> v;
        gs.addDoubleEdge(u - 1, v - 1, i);
    }

    std::vector<Edge> edges = gs.getEdges();

    Graph gt = gs;

    int s = 0;
    int t = 0;
    std::cin >> s >> t;

    --s;
    --t;

    gs.bfs(s);
    gt.bfs(t);

    std::vector<int> ds = gs.getDistance();
    std::vector<int> dt = gt.getDistance();

    int best_edges_count = 0;
    for (int i = 0; i < edges.size(); ++i) {
        Edge cur_edge = edges[i];
        int from = cur_edge.from;
        int to = cur_edge.to;

        if (ds[from] + 1 + dt[to] == ds[t]) {
            ++best_edges_count;
        }

    }

    std::cout << static_cast<int>(edges.size() / 2) - best_edges_count;

    return 0;
}