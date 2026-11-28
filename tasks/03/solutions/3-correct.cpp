#define _CRT_SECURE_NO_WARNINGS
//#pragma comment(linker, "/STACK:256000000")
#include <iostream>
#include <fstream>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <cstring>
#include <algorithm>
#include <vector>
#include <string>
#include <map>
#include <set>
#include <queue>
#include <deque>
#include <bitset>
#include <unordered_map>
#include <unordered_set>
#include <cassert>

using namespace std;

template<class T> bool uin(T &a, T b) { return a > b ? (a = b, true) : false; }
template<class T> bool uax(T &a, T b) { return a < b ? (a = b, true) : false; }

typedef unsigned long long ull;
typedef long long ll;
typedef long double ld;
typedef pair<int, int> pii;
typedef pair<ll, ll> pll;
typedef vector<int> vi;

#define TASK "cbs"
#define forn(i, n) for (int i = 0; i < (int)n; i++)
#define for1(i, n) for (int i = 1; i <= (int)n; i++)
#define mk make_pair
#define pk	push_back
#define all(v) v.begin(), v.end()
#define TIME clock() * 1.0 / CLOCKS_PER_SEC

const int MAXN = (int)2e3 + 7;
const int MAXL = (int)2e3 + 7;
const int MAXK = 20;

int solve();

int main()
{
#ifdef _DEBUG
	freopen("input.txt", "r", stdin), freopen("output.txt", "w", stdout);
#else
	//freopen(TASK".in", "r", stdin), freopen(TASK".out", "w", stdout);
#endif
	return solve();
}

struct str {
	string s;
	int num;

	bool operator <(const str &s2) const {
		return s < s2.s;
	}
} a[MAXN];

int n, q;
string s[MAXN];
int com[MAXN], lcp[MAXN][MAXN], d[MAXN][MAXN], ask[MAXK], dist[MAXN], pr[MAXN];
bool used[MAXN];

int prv(int i) {
	return (i ? i - 1 : n - 1);
}

int nxt(int i) {
	return (i + 1) % n;
}

void dijkstra(int start){
	fill(dist, dist + n, MAXL);
	fill(used, used + n, false);
	dist[start] = 0;
	forn(i, n) {
		int ind = -1;
		forn(j, n) {
			if (dist[j] < MAXL && !used[j] && (ind == -1 || dist[j] < dist[ind])) {
				ind = j;
			}
		}
		if (ind == -1) break;
		used[ind] = true;
		forn(to, n) {
			int nd = dist[ind] + d[ind][to];
			if (dist[to] > nd) {
				dist[to] = nd;
				pr[to] = ind;
			}
		}
	}
}

void printans(int from, int to) {
	dijkstra(from);
	printf("%d\n", dist[to]);
	vector<string> vans;
	for (int v = to; v != from; v = pr[v]) {
		if (v == nxt(pr[v])) {
			vans.pk("down");
		}
		else if (v == prv(pr[v])) {
			vans.pk("up");
		}
		else {
			string sans = "Alt";
			forn(i, d[pr[v]][v] - 1) {
				sans += "\n";
				sans += s[v][i];
			}
			vans.pk(sans);
		}
	}
	reverse(all(vans));
	for (auto s : vans) {
		cout << s << '\n';
	}
}

int solve()
{
	cin >> n;
	forn(i, n) {
		cin >> s[i];
		a[i].s = s[i];
		a[i].num = i;
	}
	cin >> q;

	sort(a, a + n);

	for1(i, n - 1) {
		int cur = 0;
		int minlen = min(a[i - 1].s.length(), a[i].s.length());
		while (cur < minlen && a[i - 1].s[cur] == a[i].s[cur]) cur++;
		com[i] = cur;
	}
	forn(i, n) {
		int minim = MAXL;
		for (int j = i + 1; j < n; j++) {
			uin(minim, com[j]);
			lcp[a[i].num][a[j].num] = minim;
			lcp[a[j].num][a[i].num] = minim;
		}
	}

	forn(i, n) {
		int maxim = 0;
		for (int j = prv(i); j != i; j = prv(j)) {
			uax(maxim, lcp[j][i]);
			if (maxim != s[i].length()) {
				d[j][i] = maxim + 2;
			}
			else {
				d[j][i] = MAXL;
			}
		}
	}
	forn(i, n) {
		d[i][nxt(i)] = d[i][prv(i)] = 1;
	}
	for1(i, q) {
		cin >> ask[i];
		ask[i]--;
	}

	for1(i, q) {
		printans(ask[i - 1], ask[i]);
	}
	return 0;
}
