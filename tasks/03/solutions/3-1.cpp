#include <iostream>
#include <set>
#include <vector>
#include <map>
#include <string>

enum struct SitType {
    ALT,
    DOWN,
    UP
};
struct Situation {
public:
    size_t father;
    SitType sit_type;
    size_t count;
};


int main() {
    size_t n, k;
    std::cin >> n;
    size_t x0 = 239;
    size_t p = 1e9 + 7;
    size_t mx_len = 0;
    std::vector<std::vector<size_t>> hash(n);
    std::vector<std::string> table(n);
    for (size_t i = 0; i < n; ++i) {
        std::vector<size_t> h = {0};
        std::string temp;
        std::cin >> temp;
        for (size_t j = 0; j < temp.size(); ++j) {
            h.push_back(h[j] * x0 + temp[j] % p);
        }
        hash[i] = h;
        table[i] = temp;
        if (temp.size() > mx_len) {
            mx_len = temp.size();
        }
    }

    std::cin >> k;
    std::vector<size_t> way(k + 1);
    way[0] = 0;
    for (size_t i = 1; i < k + 1; ++i) {
        std::cin >> way[i];
        --way[i];
    }
    size_t mx = 99999999;

    for (size_t ind = 0; ind < k; ++ind) {
        size_t from = way[ind];
        size_t to = way[ind + 1];
        std::vector<size_t> dist(n, mx);
        std::set<std::pair<size_t, size_t>> need;
        std::vector<bool> visited(n, false);

        dist[from] = 0;

        need.insert({0, from});
        std::vector<Situation> fathers(n);

        while (true) {
            size_t mn = mx;
            int mn_ind = -1;
            for (int i = 0; i < n; ++i) {
                if (!visited[i] && dist[i] < mn) {
                    mn = dist[i];
                    mn_ind = i;
                }
            }
            if (mn_ind == -1) {
                break;
            }
            //std::cout << mn_ind << std::endl;
            visited[mn_ind] = true;
            for (size_t i = 1; i < n - 1; ++i) {
                if (dist[mn_ind] + i < dist[(mn_ind + i) % n]) {
                    dist[(mn_ind + i) % n] = dist[mn_ind] + i;
                    fathers[(mn_ind + i) % n] = Situation{static_cast<size_t>(mn_ind), SitType::DOWN, i};
                }
            }
            for (size_t i = 1; i < n - 1; ++i) {
                if (dist[mn_ind] + i < dist[(n + mn_ind - i) % n]) {
                    dist[(n + mn_ind - i) % n] = dist[mn_ind] + i;
                    fathers[(n + mn_ind - i) % n] = Situation{static_cast<size_t>(mn_ind), SitType::UP, i};
                }
            }
            for (size_t ln = 1; ln <= mx_len; ++ln) {
                std::set<size_t> ln_set = {};
                for (size_t i = 1; i < n - 1; ++i) {
                    if (ln_set.count(hash[(mn_ind + i) % n][ln]) == 0 &&
                        dist[mn_ind] + ln + 1 < dist[(mn_ind + i) % n]) {
                        dist[(mn_ind + i) % n] = dist[mn_ind] + ln + 1;
                        fathers[(mn_ind + i) % n] = Situation{static_cast<size_t>(mn_ind), SitType::ALT, ln};
                        ln_set.insert(hash[(mn_ind + i) % n][ln]);
                    }
                }
            }
        }
        std::cout << dist[to] << std::endl;
        size_t now = to;
        std::vector<std::string> out;
        while (now != from) {
            if (fathers[now].sit_type == SitType::ALT) {
                std::string srez = table[now].substr(0, fathers[now].count);
                for (size_t i = srez.size() - 1; i + 1 >= 1; --i) {
                    out.push_back(std::string{srez[i]});
                }
                out.emplace_back("Alt");
            } else if (fathers[now].sit_type == SitType::UP) {
                for (size_t dop = 0; dop < fathers[now].count; ++dop) {
                    out.emplace_back("up");
                }
            } else {
                for (size_t dop = 0; dop < fathers[now].count; ++dop) {
                    out.emplace_back("down");
                }
            }
            now = fathers[now].father;
        }
        for (size_t i = out.size() - 1; i + 1 >= 1; --i) {
            std::cout << out[i] << std::endl;
        }
    }

    return 0;
}
