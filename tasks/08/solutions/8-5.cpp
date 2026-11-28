#include <iostream>
#include <vector>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <set>
#include <map>
#include <queue>

#define ll long long
#define ld long double
#define all(x) x.begin(), x.end()
#define MAXN 3'000'00
#define EPS 1e-10

using namespace std;

ll cost[MAXN], deg[MAXN];
ll timer = 0;

ll n, m, s, t;

signed main() {

    ios_base::sync_with_stdio(false);

    cout.tie(NULL);
    cin.tie(NULL);

    cin >> n >> m;

    vector<vector<pair<ll, ll>>> g(n);
    vector<ll> edge_used(m, 0);
    vector<ll> dist(n, numeric_limits<ll>::max());


    for (ll j = 0; j < m; j++) {
        ll u, v;
        cin >> u >> v;
        u--;
        v--;

        g[v].push_back({u, j});

        g[u].push_back({v, j});

    }
    cin >> s >> t;
    s--;
    t--;

    dist[s] = 0;
    queue<ll> q;
    q.push(s);

    while (!q.empty()) {
        ll p = q.front();
        q.pop();

        for (auto to : g[p]) {
            if (dist[p] + 1 < dist[to.first]) {
                dist[to.first] = dist[p] + 1;
                q.push(to.first);
            }
        }
    }

    q.push(t);

    while (!q.empty()) {
        ll p = q.front();
        q.pop();

        for (auto to : g[p]) {
            if (dist[to.first] == dist[p] - 1) {
                edge_used[to.second] = 1;
                q.push(to.first);
            }
        }
    }

    ll cnt = 0;
    for (ll j = 0; j < m; j++) {
        if (edge_used[j]) {
            cnt++;
        }
    }

    cout << m - cnt << "\n";
}