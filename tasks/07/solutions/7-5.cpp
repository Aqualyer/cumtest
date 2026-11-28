#include <iostream>
#include <vector>
#include <unordered_set>
#include <cmath>
#include <algorithm>
using namespace std;
bool check(vector<vector<int>>&table, vector<int>&res) {

}

int main() {
    int k;
    cin >> k;
    vector<int>res(k);
    for(int i = 0; i < k; i++) {
        cin >> res[i];
    }
    vector<vector<int>>table(k , vector<int>(k, 0));
    vector<bool>used(k);
    while(find(used.begin(), used.end(), false) != used.end()) {
        int min_res = 1000;
        int min_num;
        for(int i = 0; i < k; i++) {
            if (!used[i] && res[i] <= min_res) {
                min_res = res[i];
                min_num = i;
            }
        }
        used[min_num] = true;
        for(int i = k - 1; i >= 0; i--) {
            if (!used[i]) {
                if (res[min_num] > 0) {
                    table[min_num][i] = 1;
                    table[i][min_num] = 1;
                    res[min_num] -= 1;
                    res[i] -= 1;
                } else {
                    table[min_num][i] = 0;
                    table[i][min_num] = 2;
                    res[i] -= 2;
                }
            }
        }
/*
        for(auto i : table) {
            for(auto j : i) {
                cout << j << " ";
            }
            cout << endl;
        }
        cout << endl;
*/
    }
    for(auto i : table) {
        for(auto j : i) {
            cout << j << " ";
        }
        cout << "\n";
    }
}