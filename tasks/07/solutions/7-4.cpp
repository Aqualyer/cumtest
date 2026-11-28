#include <algorithm>
#include <array>
#include <iostream>
#include <utility>
#include <vector>

int main() {
  std::ios_base::sync_with_stdio(false);
  std::cin.tie(nullptr);
  std::cout.tie(nullptr);
  size_t k;
  std::cin >> k;
  std::vector<size_t> scores(k);
  for (size_t i = 0; i < k; ++i) {
    std::cin >> scores[i];
  }
  std::vector<std::vector<size_t>> table(k, std::vector<size_t>(k, 0));
  for (size_t i = 0; i < k; ++i) {
    const size_t row = k - i - 1;
    for (size_t j = i + 1; j < k; ++j) {
      const size_t col = k - j - 1;
      const size_t remaining_cols = col + 1;
      if (scores[row] > 0 && scores[row] < 2 * remaining_cols) {
        table[row][col] = 1;
        table[col][row] = 1;
        --scores[row];
        --scores[col];
      } else if (scores[row] > 0) {
        table[row][col] = 2;
        scores[row] -= 2;
      } else {
        table[col][row] = 2;
        scores[col] -= 2;
      }
    }
  }
  for (const std::vector<size_t>& row : table) {
    for (const size_t i : row) {
      std::cout << i << ' ';
    }
    std::cout << '\n';
  }
  return 0;
}