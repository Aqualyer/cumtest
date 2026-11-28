#include <algorithm>
#include <iostream>
#include <vector>
#include <queue>
#include <utility>

int N;
int M;
std::vector<int> bfs(int start, std::vector<std::vector<int>>& graph) {
    std::vector<int> distances(N, -1);
    std::queue<int> q;
    q.push(start);
    distances[start] = 0;
    while (!q.empty()) {
        int cur = q.front();
        q.pop();
        for (int v : graph[cur]) {
            if (distances[v] == -1) {
                distances[v] = distances[cur] + 1;
                q.push(v);
            }
        }
    }
    return distances;
}

int main() {
    std::cin >> N >> M;
    std::vector<std::vector<int>> graph(N, std::vector<int>(N));
    std::vector<std::pair<int, int>> edges(M);
    for (int i = 0; i < M; ++i) {
        int u;
        int v;
        std::cin >> u >> v;
        --u; --v;
        graph[u].push_back(v);
        graph[v].push_back(u);
        edges[i] = {u, v};
    }
    int S;
    int T;
    std::cin >> S >> T;
    --S;
    --T;
    std::vector<int> dist_s = bfs(S, graph);
    std::vector<int> dist_t = bfs(T, graph);

    int shortest_len = dist_s[T];
    int redundant_count = 0;

    for (const auto& edge : edges) {
        int u = edge.first;
        int v = edge.second;
        bool on_shortest_path = false;
        if (dist_s[u] != -1 && dist_t[v] != -1 && dist_s[u] + 1 + dist_t[v] == shortest_len) {
            on_shortest_path = true;
        }
        if (dist_s[v] != -1 && dist_t[u] != -1 && dist_s[v] + 1 + dist_t[u] == shortest_len) {
            on_shortest_path = true;
        }
        if (!on_shortest_path) {
            ++redundant_count;
        }
    }
    std::cout << redundant_count << std::endl;
    return 0;
}