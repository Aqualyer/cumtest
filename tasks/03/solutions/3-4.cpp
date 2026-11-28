#include <algorithm>
#include <iostream>
#include <set>
#include <string>
#include <string_view>
#include <tuple>
#include <unordered_map>
#include <vector>

struct Compare {
    bool operator()(const std::pair<int, int> &left, const std::pair<int, int> &right) const {
        if (left.second == -1 && right.second == -1) {
            return left.first < right.first;
        }
        if (left.second == -1) {
            return false;
        }
        if (right.second == -1) {
            return true;
        }
        if (left.second != right.second) {
            return left.second < right.second;
        }
        return left.first < right.first;
    }
};

void dijkstra(int start, int finish, const std::vector<std::unordered_map<int, std::tuple<int, int, int>>> &adjacency_list,
              const std::vector<std::string> &files_names) {
    std::vector<std::pair<int, int>> distances(adjacency_list.size(), {-1, -1});
    std::set<std::pair<int, int>, Compare> values;
    distances[start].second = 0;
    for (int i = 0; i < distances.size(); ++i) {
        values.insert({i, distances[i].second});
    }
    while (!values.empty() && values.begin()->second != -1) {
        int current_value = values.begin()->first;
        values.erase(values.begin());
        for (const auto &[neighbour, neig_values] : adjacency_list[current_value]) {
            int dist = std::get<1>(neig_values);
            if (distances[neighbour].second == -1 || distances[current_value].second + dist < distances[neighbour].second) {
                if (values.find({neighbour, distances[neighbour].second}) != values.end()) {
                    values.erase({neighbour, distances[neighbour].second});
                }
                distances[neighbour].first = current_value;
                distances[neighbour].second = distances[current_value].second + dist;
                values.insert({neighbour, distances[neighbour].second});
            }
        }
    }
    std::vector<int> result_path;
    int path_len = 0;
    int last_vertex = finish;
    while (last_vertex != -1) {
        result_path.push_back(last_vertex);
        last_vertex = distances[last_vertex].first;
    }
    for (int i = result_path.size() - 1; i > 0; --i) {
        path_len += std::get<1>(adjacency_list[result_path[i]].at(result_path[i - 1]));
    }
    std::cout << path_len << std::endl;
    for (int i = result_path.size() - 1; i > 0; --i) {
        int cur_type = std::get<0>(adjacency_list[result_path[i]].at(result_path[i - 1]));
        int len = std::get<1>(adjacency_list[result_path[i]].at(result_path[i - 1]));
        std::string command;
        if (cur_type == 0) {
            command = "up";
        } else if (cur_type == 1) {
            command = "down";
        } else {
            command = files_names[std::get<2>(adjacency_list[result_path[i]].at(result_path[i - 1]))].substr(0, len - 1);
        }
        if (cur_type != 2) {
            for (int j = 0; j < len; ++j) {
                std::cout << command << std::endl;
            }
        } else {
            std::cout << "Alt" << std::endl;
            for (const auto letter : command) {
                std::cout << letter << std::endl;
            }
        }
    }
}

std::tuple<int, int, int> MinLetters(int size, int current_index, int word_index,
                                     const std::vector<std::string> &files_names,
                                     const std::vector<std::vector<int>> &max_prefixes) {
    int up_value = 0;
    int down_value = 0;
    if (word_index > current_index) {
        down_value = word_index - current_index;
    } else {
        down_value = size + word_index - current_index;
    }
    up_value = size - down_value;
    std::string alt_value;
    int max_value = max_prefixes[word_index][current_index];
    if (max_value == files_names[word_index].size()) {
        if (up_value < down_value) {
            return {0, up_value, 0};
        }
        return {1, down_value, 0};
    }
    if (up_value <= down_value && up_value <= alt_value.size() + 1) {
        return {0, up_value, 0};
    } else if (down_value <= up_value && down_value <= max_value + 2) {
        return {1, down_value, 0};
    } else {
        return {2, max_value + 2, word_index};
    }
}

int main() {
    int n = 0;
    std::cin >> n;
    std::vector<std::string> files_names(n);
    for (int i = 0; i < n; ++i) {
        std::cin >> files_names[i];
    }
    int k = 0;
    std::cin >> k;
    ++k;
    std::vector<int> order(k);
    order[0] = 0;
    for (int i = 1; i < k; ++i) {
        int val = 0;
        std::cin >> val;
        --val;
        order[i] = val;
    }
    std::vector<std::vector<int>> hashes(n);
    for (int i = 0; i < n; ++i) {
        hashes[i].push_back(0);
        for (int j = 0; j < files_names[i].size(); ++j) {
            hashes[i].push_back(((7727 * hashes[i][hashes[i].size() - 1]) + files_names[i][j]) % 99733);
        }
    }
    std::vector<std::vector<int>> prefix_data(n, std::vector<int>(n));
    for (int i = 0; i < n; ++i) {
        for (int j = i; j < n; ++j) {
            int left = 0;
            int right = std::min(files_names[i].size(), files_names[j].size());
            while (left < right) {
                int middle = (left + right) / 2;
                if (hashes[i][middle + 1] == hashes[j][middle + 1]) {
                    left = middle + 1;
                } else {
                    right = middle;
                }
            }
            prefix_data[i][j] = left;
            prefix_data[j][i] = left;
        }
    }
    std::vector<std::vector<int>> max_prefixes(n, std::vector<int>(n));
    for (int i = 0; i < n; ++i) {
        max_prefixes[i][i] = 0;
        for (int j = (i + n - 1) % n; j != i; j = (j + n - 1) % n) {
            max_prefixes[i][j] = std::max(max_prefixes[i][(j + 1) % n], prefix_data[i][j]);
        }
    }
    std::vector<std::unordered_map<int, std::tuple<int, int, int>>> adjacency_list(n);
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            auto value = MinLetters(n, i, j, files_names, max_prefixes);
            if (std::get<0>(value) == 2 || std::get<1>(value) == 1) {
                adjacency_list[i][j] = value;
            }
        }
    }

    for (int i = 0; i < k - 1; ++i) {
        dijkstra(order[i], order[i + 1], adjacency_list, files_names);
    }
    return 0;
}
