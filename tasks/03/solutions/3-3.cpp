    #include <algorithm>
    #include <vector>
    #include <iostream>
    #include <queue>
    #include <iomanip>

    #define ff first
    #define ss second


    const int inf = 1000000000;
    const int N = 1000 + 3;
    using namespace std;

    typedef long long ll;
    typedef pair <int, int> pii;

    class Graph {
    public:
        int n_;
        vector <vector <pair <pii, int> > > v;
        Graph(int n) {
            n_ = n;
            v.resize(n);
        }

        vector <int> dj(int st, vector<pair <pii, int> >& pr) {
            vector <int> dst(n_, inf);
            pr.clear();
            pr.resize(n_);
            priority_queue<pii, vector <pii>, greater<pii> > q;
            dst[st] = 0;
            q.push({0, st});
            while (!q.empty()) {
                int x = q.top().ss;
                q.pop();
                for (auto u: v[x]) {
                    if (dst[u.ff.ff] > dst[x] + u.ff.ss) {
                        dst[u.ff.ff] = dst[x] + u.ff.ss;
                        pr[u.ff.ff] = {{x, u.ff.ss}, u.ss};
                        q.push({dst[u.ff.ff], u.ff.ff});
                    }
                }
            }
            return dst;
        }
    };

    int max_substr(string &a, string &b, int i) {
        while (i < min(a.size(), b.size()) && a[i] == b[i]) ++i;
        return i;
    }

    int32_t main()
    {
        ios_base::sync_with_stdio(0);
        cin.tie(0);
        int n;
        cin >> n;
        Graph g(n);
        vector <string> s(n);
        for (int i = 0; i < n; i++) {
            cin >> s[i];
        }

        for (int i = 0; i < n; i++) {
            g.v[i].push_back({{(i + 1) % n, 1}, 1});
        }

        for (int i = 1; i < n; i++) {
            g.v[i].push_back({{i - 1, 1}, 0});
        }
        g.v[0].push_back({{n - 1, 1}, 0});

        for (int j = 0; j < n; j++) {
            int mx = 0;
            for (int i = 1; i < n; i++) {
                int pos = j - i;
                if (pos < 0) pos += n;

                mx = max(mx, max_substr(s[j], s[pos], mx));

                if (mx != s[j].size())
                    g.v[pos].push_back({{j, mx + 2}, 2});
            }
        }

        int k;
        cin >> k;
        int was = 0;

        for (int i = 0; i < k; i++) {
            int now;
            cin >> now;
            --now;
            vector<pair <pii, int> > pr;
            g.dj(was, pr);

            vector <pair <pii, pii>>  way;

            int st = now;
            while (st != was) {
                way.push_back({pr[st].ff, {pr[st].ss, st}});
                st = pr[st].ff.ff;
            }
            reverse(way.begin(), way.end());

            int sum = 0;
            for (auto u: way) sum += u.ff.ss;
            cout << sum << "\n";
            for (auto u: way) {
                if (u.ss.ff == 0) {
                    for (int j = 0; j < u.ff.ss; j++)
                        cout << "up\n";
                } else
                if (u.ss.ff == 1) {
                    for (int j = 0; j < u.ff.ss; j++)
                        cout << "down\n";
                } else
                if (u.ss.ff == 2) {
                    cout << "Alt\n";
                    for (int j = 0; j < u.ff.ss - 1; j++) {
                        cout << s[u.ss.ss][j] << "\n";
                    }
                }
            }
            was = now;
        }

        return 0;

    }
