#include <algorithm>
#include <iostream>
#include <map>
#include <set>
#include <vector>
#include <utility>

struct team {
    int points;
    int number;
    std::vector<int> results;
    bool full = false;
};

bool operator<(const team& a, const team& b) {return a.points > b.points;}

int main() {
    int k;
    std::cin >> k;
    std::vector<int> results(k);
    for (int i = 0; i < k; ++i)
        std::cin >> results[i];
    std::vector<team> teams(k), result;
    for (int i = 0; i < k; ++i)
        teams[i] = {0, i, std::vector<int> (k)};
    for (int i = 0; i < k; ++i) {
        auto& team = teams.back();
        for (int j = teams.size() - 2; j >= 0; --j) {
            if (team.points < results[k - i - 1]) {
                team.results[teams[j].number] = 1;
                teams[j].results[team.number] = 1;
                ++team.points;
                ++teams[j].points;
            } else {
                team.results[teams[j].number] = 0;
                teams[j].results[team.number] = 2;
                teams[j].points += 2;
            }
        }
        result.push_back(team);
        teams.pop_back();
        std::sort(teams.begin(), teams.end());
    }
    std::sort(result.begin(), result.end());
    std::vector<std::vector<int>> table(k, std::vector<int>(k));
    for(int i = 0; i < k; ++i) {
        for (int j = 0; j < k; ++j) {
            if (i == j) {
                table[i][j] = 0;
            } else {
                table[i][j] = result[i].results[result[j].number];
                table[j][i] = result[j].results[result[i].number];
            }
        }
    }
    for(int i = 0; i < k; ++i) {
        for (int j = 0; j < k; ++j)
            std::cout << table[i][j] << ' ';
        std::cout << '\n';
    }
    return 0;
}