#include <iostream>
#include <vector>
#include <cmath>
#include <tuple>
#include <algorithm>
#include <unordered_map>
#include <set>

using namespace std;
int get_count(int geq_than, set<pair<int, int>>& have) {
	int cnt = 0;
	for (auto& [val, id] : have) {
		if (-val >= geq_than) {
			++cnt;
		}
	}
	return cnt;
}
int main() {
	int n;
	cin >> n;
	vector<int> a(n);
	set<pair<int, int>> have;
	for (int i = 0; i < n; ++i) {
		cin >> a[i];
		have.insert({ -a[i], i });
	}
	vector<vector<int>> ans(n, vector<int>(n, 0));
	while (!have.empty()) {
		--n;
		auto [cnt, ind] = *have.begin();
		cnt = -cnt;
		have.erase(have.begin());
		int win = 0, lose = 0, draw = 0;
		for (int w = 0; w <= n; ++w) {
			int d = a[ind] - 2 * w;
			int cnt2 = get_count(2, have), cnt1 = get_count(1, have);
			if (w + d <= n && cnt1 >= d + w && cnt2 >= w) {
				win = w, lose = n - w - d, draw = d;
				break;
			}
		}
		set<pair<int, int>> tmp;
		while (lose > 0) {
			--lose;
			auto [x, id] = *have.begin();
			have.erase(have.begin());
			a[id] -= 2;
			tmp.insert({ -a[id], id });
			ans[id][ind] = 2;
		}
		while (draw > 0) {
			--draw;
			auto [x, id] = *have.begin();
			have.erase(have.begin());
			a[id] -= 1;
			tmp.insert({ -a[id], id });
			ans[ind][id] = ans[id][ind] = 1;
		}
		for (auto& [x, id] : have) {
			ans[ind][id] = 2;
		}
		have.insert(tmp.begin(), tmp.end());
	}
	for (int i = 0; i < ans.size(); ++i) {
		for (int j = 0; j < ans[i].size(); ++j) {
			cout << ans[i][j] << " ";
		}
		cout << "\n";
	}
	return 0;
}