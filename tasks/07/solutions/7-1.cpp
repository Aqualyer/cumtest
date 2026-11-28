#include <algorithm>
#include <iostream>
#include <vector>

using namespace std;

ostream &operator<<(ostream &out, const vector<vector<int>> &v)
{
    for (auto &it: v)
    {
        for (auto &el: it)
            out << el << " ";
        out << "\n";
    }
    return out;
}

ostream &operator<<(ostream &out, const vector<int> &v)
{
    for (auto &el: v)
        out << el << " ";

    return out;
}

int main()
{
    ios_base::sync_with_stdio(false);
    cin.tie(nullptr);

    int k;
    cin >> k;
    vector<int> v(k);
    vector<vector<int>> table(k, vector<int>(k, 0));
    for (int i = k - 1; i >= 0; --i)
        cin >> v[i];

    for (size_t i = 0; i != k; ++i)
    {
        sort(v.begin() + i, v.end());
        for (size_t j = i; j != k; ++j)
        {
            if (i == j)
                continue;

            if (v[i] != 0)
            {
                table[i][j] = 1;
                table[j][i] = 1;
                v[j] -= 1;
                v[i] -= 1;
            } else
            {
                table[i][j] = 2;
                table[j][i] = 0;
                v[j] -= 2;
            }
        }
    }
    cout << table;
    return 0;
}