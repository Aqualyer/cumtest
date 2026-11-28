#include <iostream>
#include <vector>
#include <queue>

using namespace std;
vector<int> adj[100002];
int distS[100002];
int distT[100002];
int edgeA[100002];
int edgeB[10002];

int main() {

    int n, m;
    if (!(cin >> n >> m)) return 0;
    for (int i = 0; i < m; i++) {
        cin >> edgeA[i] >> edgeB[i];
        adj[edgeA[i]].push_back(edgeB[i]);
        adj[edgeB[i]].push_back(edgeA[i]);
    }

    int s, t;
    cin >> s >> t;
    for (int i = 1; i <= n; i++) {
        distS[i] = -1;
        distT[i] = -1;
    }
    queue<int> q;
    q.push(s);
    distS[s] = 0;
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        for (int v : adj[u]) {
            if (distS[v] == -1) {
                distS[v] = distS[u] + 1;
                q.push(v);
            }
        }
    }
    q.push(t);
    distT[t] = 0;
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        for (int v : adj[u]) {
            if (distT[v] == -1) {
                distT[v] = distT[u] + 1;
                q.push(v);
            }
        }
    }

    int shortestPath = distS[t];
    int extraEdges = 0;
    for (int i = 0; i < m; i++) {
        int u = edgeA[i];
        int v = edgeB[i];
        bool onPath = false;
        if (distS[u] != -1 && distT[v] != -1) {
            if (distS[u] + 1 + distT[v] == shortestPath) onPath = true;
        }
        if (distS[v] != -1 && distT[u] != -1) {
            if (distS[v] + 1 + distT[u] == shortestPath) onPath = true;
        }
        if (!onPath) {
            extraEdges++;
        }
    }
    cout << extraEdges << endl;
    return 0;
}