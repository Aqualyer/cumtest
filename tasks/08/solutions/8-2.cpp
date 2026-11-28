#include <algorithm>
#include <iostream>
#include <vector>
#include <unordered_map>
#include <unordered_set>
#include <set>
#include <queue>

#define int long long

using namespace std;

vector<unordered_set<int>> gr;
queue<int> q;
vector<int> md;
vector<int> ec;

void bfs(int s, int e) {
    md[s] = 0;
    q.push(s);
    while (!q.empty()) {
        int v = q.front();
        q.pop();
        for (auto u : gr[v]) {
            if (md[u] == 1e9) {
                md[u] = md[v] + 1;
                if (u == e) return;
                q.push(u);
            }
        }
    }
}

int ans;
int n;

int ind(int v, int u) {
    int t1 = min(v, u);
    int t2 = max(v, u);
    return t1 * n + t2;
}

void solve(int v, int s) {
    if (v == s) return;
    for (auto u : gr[v]) {
        if (md[v] - md[u] == 1) {
            ans -= ec[ind(v, u)];
            solve(u, s);
        }
    }
}


int32_t main() {
    ios_base::sync_with_stdio(false);
    cin.tie(nullptr);
    int m;
    cin >> n >> m;
    gr.resize(n);
    md.resize(n, 1e9);
    ec.resize(n * n, 0);
    int v, u;
    for (int i = 0; i < m; ++i) {
        cin >> v >> u;
        --v; --u;
        gr[v].insert(u);
        gr[u].insert(v);
        ++ec[ind(v, u)];
    }
    int s, e;
    cin >> s >> e;
    --s; --e;
    bfs(s, e);
    ans = m;
    solve(e, s);
    cout << ans << '\n';
    return 0;
}