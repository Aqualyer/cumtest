#include <iostream>
#include <vector>
#include <iomanip>
#include <string>
#include <algorithm>
#include <math.h>
#include <map>
#include <set>
#include <queue>
#include <deque>

using namespace std;

const int INF = 2e9 + 10;

struct edge {
	int to = 0, w = 0;
	edge() {};
	edge(int To, int W) {
		to = To; w = W;
	}
};

vector<int> dijkstra(int x, vector<vector<edge>>& g, vector<int>& from, vector<int>& weight, int n) {
	priority_queue<pair<double, int>> q;
	vector<int> used(n + 1, 0);
	vector<int> dis(n + 1, INF);
	dis[x] = 0;
	q.push({ 0, x });
	while (!q.empty()) {
		auto y = q.top(); q.pop();
		int v = y.second;
		if (used[v]) continue;
		used[v] = 1;
		for (auto e : g[v]) {
			if (dis[v] + e.w < dis[e.to]) {
				dis[e.to] = dis[v] + e.w; q.push({ -dis[e.to], e.to });
				from[e.to] = v;
				weight[e.to] = e.w;
			}
		}
	}
	return dis;
}

void calc_hash(vector<int>& hashes, string& str, int p, int mod) {
	int n = str.size();
	hashes.assign(n + 1, 0);
	vector<int64_t> pw(n + 1, 1);
	for (int i = 1; i <= n; i++) {
		pw[i] = (pw[i - 1] * p) % mod;
	}
	for (int i = 1; i <= n; i++) {
		hashes[i] = (hashes[i - 1] + pw[i] * (str[i - 1] - 'a' + 1)) % mod;
	}
}

int main() {
	ios_base::sync_with_stdio(0); cin.tie(0); cout.tie(0);
	int n; cin >> n; vector<string> files(n + 1, "");
	for (int i = 1; i <= n; i++)cin >> files[i];
	vector<vector<edge>> g(n + 1, vector<edge>(0));
	vector<vector<int>> hash1(n + 1, vector<int>(0)), hash2(n + 1, vector<int>(0));
	int k; cin >> k; vector<int> order;
	for (int i = 0; i < k; i++) {
		int x; cin >> x; order.push_back(x);
	}
	for (int i = 1; i <= n; i++) {
		calc_hash(hash1[i], files[i], 29, 1'000'000'007);
		calc_hash(hash2[i], files[i], 31, 1'000'000'009);
	}
	for (int i = 0; i < n; i++) {
		g[i + 1].push_back({ (i + 1) % n + 1, 1 });
		g[(i + 1) % n + 1].push_back({ i + 1, 1 });
	}
	for (int i = 0; i < n; i++) {
		int pref = 1;
		for (int j = i - 1; j > i - n; j--) {
			int u = (j + n) % n;
			while (files[u + 1].size() >= pref && files[i + 1].size() >= pref &&
				hash1[i + 1][pref] == hash1[u + 1][pref] &&
				hash2[i + 1][pref] == hash2[u + 1][pref]) {
				pref++;
			}
			if (pref > files[u + 1].size() && pref <= files[u + 1].size()) {
				g[u + 1].push_back({ i + 1, pref + 1 });
			}
			else if (files[u + 1].size() < pref || files[i + 1].size() < pref) break;
			g[u + 1].push_back({ i + 1, pref + 1 });
		}
	}
	int prev = 1;
	for (auto i : order) {
		vector<int> from(n + 1, 0), weight(n + 1, 0);
		vector<int> dis = dijkstra(prev, g, from, weight, n);
		cout << dis[i] << '\n';
		int x = i;
		vector<string> arr;
		while (x != prev) {
			if (weight[x] == 1) {
				if (from[x] + 1 == x || (from[x] == n && x == 1)) arr.push_back("down");
				else arr.push_back("up");
			}
			else {
				for (int i = weight[x] - 2; i >= 0; i--) {
					arr.push_back(files[x].substr(i, 1));
				}
				arr.push_back("Alt");
			}
			x = from[x];
		}
		reverse(arr.begin(), arr.end());
		for (auto u : arr) cout << u << '\n';
		prev = i;
	}
	return 0;
}
