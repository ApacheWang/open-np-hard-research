#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {

constexpr int kMaximumVariables = 7;

struct Cover {
    std::uint64_t low = 0;
    std::uint64_t high = 0;
};

Cover operator^(Cover left, Cover right) {
    return {left.low ^ right.low, left.high ^ right.high};
}

bool empty(Cover cover) {
    return cover.low == 0 && cover.high == 0;
}

Cover point_bit(int point) {
    if (point < 64) {
        return {std::uint64_t{1} << point, 0};
    }
    return {0, std::uint64_t{1} << (point - 64)};
}

bool subset_of(Cover candidate, Cover remaining) {
    return (candidate.low & ~remaining.low) == 0
        && (candidate.high & ~remaining.high) == 0;
}

int first_point(Cover cover) {
    if (cover.low != 0) {
        return std::countr_zero(cover.low);
    }
    if (cover.high != 0) {
        return 64 + std::countr_zero(cover.high);
    }
    throw std::logic_error("first_point called on an empty cover");
}

void clear_first_point(Cover& cover) {
    if (cover.low != 0) {
        cover.low &= cover.low - 1;
    } else if (cover.high != 0) {
        cover.high &= cover.high - 1;
    }
}

Cover full_cover(int variable_count) {
    const int point_count = 1 << variable_count;
    if (point_count == 128) {
        return {~std::uint64_t{0}, ~std::uint64_t{0}};
    }
    if (point_count == 64) {
        return {~std::uint64_t{0}, 0};
    }
    return {(std::uint64_t{1} << point_count) - 1, 0};
}

struct Clause {
    // -1 = negative literal, 0 = absent, +1 = positive literal.
    std::array<std::int8_t, kMaximumVariables> states{};
    int width = 0;
    Cover cover{};
};

Clause make_clause(
    const std::array<std::int8_t, kMaximumVariables>& states,
    int variable_count
) {
    Clause clause;
    clause.states = states;
    for (int variable = 0; variable < variable_count; ++variable) {
        if (states[variable] != 0) {
            ++clause.width;
        }
    }

    for (int assignment = 0; assignment < (1 << variable_count); ++assignment) {
        bool falsified = true;
        for (int variable = 0; variable < variable_count; ++variable) {
            const int state = states[variable];
            if (state == 0) {
                continue;
            }
            const bool value = (assignment & (1 << variable)) != 0;
            const bool literal_true = state > 0 ? value : !value;
            if (literal_true) {
                falsified = false;
                break;
            }
        }
        if (falsified) {
            const Cover bit = point_bit(assignment);
            clause.cover.low |= bit.low;
            clause.cover.high |= bit.high;
        }
    }
    return clause;
}

std::string clause_code(const Clause& clause, int variable_count) {
    std::string code;
    code.reserve(variable_count);
    for (int variable = 0; variable < variable_count; ++variable) {
        // Lexicographic order: negative, absent, positive.
        code.push_back(static_cast<char>('1' + clause.states[variable]));
    }
    return code;
}

std::string formula_code(std::vector<Clause> formula, int variable_count) {
    std::vector<std::string> clauses;
    clauses.reserve(formula.size());
    for (const Clause& clause : formula) {
        clauses.push_back(clause_code(clause, variable_count));
    }
    std::sort(clauses.begin(), clauses.end());

    std::string code;
    for (const std::string& clause : clauses) {
        code += clause;
        code.push_back(';');
    }
    return code;
}

std::vector<std::vector<int>> decode_formula_code(
    const std::string& code,
    int variable_count
) {
    std::vector<std::vector<int>> formula;
    std::size_t offset = 0;
    while (offset < code.size()) {
        const std::size_t end = code.find(';', offset);
        if (end == std::string::npos) {
            throw std::logic_error("malformed internal formula code");
        }
        if (static_cast<int>(end - offset) != variable_count) {
            throw std::logic_error("malformed internal clause code");
        }
        std::vector<int> clause;
        for (int variable = 0; variable < variable_count; ++variable) {
            const char state = code[offset + variable];
            if (state == '0') {
                clause.push_back(-(variable + 1));
            } else if (state == '2') {
                clause.push_back(variable + 1);
            } else if (state != '1') {
                throw std::logic_error("malformed internal literal state");
            }
        }
        formula.push_back(std::move(clause));
        offset = end + 1;
    }
    return formula;
}

std::vector<Clause> candidate_clauses(
    int variable_count,
    int width,
    Cover allowed
) {
    int ternary_count = 1;
    for (int variable = 0; variable < variable_count; ++variable) {
        ternary_count *= 3;
    }

    std::vector<Clause> candidates;
    for (int encoded = 0; encoded < ternary_count; ++encoded) {
        int value = encoded;
        int actual_width = 0;
        std::array<std::int8_t, kMaximumVariables> states{};
        for (int variable = 0; variable < variable_count; ++variable) {
            const int digit = value % 3;
            value /= 3;
            states[variable] = static_cast<std::int8_t>(digit - 1);
            actual_width += states[variable] != 0;
        }
        if (actual_width != width) {
            continue;
        }
        Clause clause = make_clause(states, variable_count);
        if (subset_of(clause.cover, allowed)) {
            candidates.push_back(std::move(clause));
        }
    }
    std::sort(
        candidates.begin(),
        candidates.end(),
        [variable_count](const Clause& left, const Clause& right) {
            return clause_code(left, variable_count)
                < clause_code(right, variable_count);
        }
    );
    return candidates;
}

void generate_profiles(
    int variable_count,
    int clause_count,
    int position,
    int minimum_width,
    int scaled_weight,
    std::vector<int>& current,
    std::vector<std::vector<int>>& output
) {
    if (position == clause_count) {
        if (
            scaled_weight == (1 << variable_count)
            && std::accumulate(current.begin(), current.end(), 0)
                >= 4 * variable_count
        ) {
            output.push_back(current);
        }
        return;
    }

    for (int width = minimum_width; width <= variable_count; ++width) {
        const int contribution = 1 << (variable_count - width);
        if (scaled_weight + contribution > (1 << variable_count)) {
            continue;
        }
        current.push_back(width);
        generate_profiles(
            variable_count,
            clause_count,
            position + 1,
            width,
            scaled_weight + contribution,
            current,
            output
        );
        current.pop_back();
    }
}

std::vector<std::vector<int>> possible_profiles(int variable_count) {
    std::vector<std::vector<int>> profiles;
    std::vector<int> current;
    generate_profiles(
        variable_count,
        variable_count + 3,
        0,
        2,
        0,
        current,
        profiles
    );
    return profiles;
}

std::string signed_canonical_code(
    const std::vector<Clause>& formula,
    int variable_count
) {
    int minimum_width = variable_count + 1;
    for (const Clause& clause : formula) {
        minimum_width = std::min(minimum_width, clause.width);
    }

    std::string best;
    bool have_best = false;
    for (const Clause& anchor : formula) {
        if (anchor.width != minimum_width) {
            continue;
        }

        std::vector<int> inside;
        std::vector<int> outside;
        for (int variable = 0; variable < variable_count; ++variable) {
            (anchor.states[variable] == 0 ? outside : inside).push_back(variable);
        }
        std::sort(inside.begin(), inside.end());
        do {
            std::sort(outside.begin(), outside.end());
            do {
                const int free_flip_count = 1 << (variable_count - minimum_width);
                for (int flip_mask = 0; flip_mask < free_flip_count; ++flip_mask) {
                    std::array<int, kMaximumVariables> new_position{};
                    std::array<int, kMaximumVariables> sign_flip{};
                    for (int index = 0; index < minimum_width; ++index) {
                        const int old_variable = inside[index];
                        new_position[old_variable] = index;
                        sign_flip[old_variable] = anchor.states[old_variable];
                    }
                    for (
                        int index = 0;
                        index < variable_count - minimum_width;
                        ++index
                    ) {
                        const int old_variable = outside[index];
                        new_position[old_variable] = minimum_width + index;
                        sign_flip[old_variable] = (flip_mask & (1 << index)) ? -1 : 1;
                    }

                    std::vector<Clause> transformed;
                    transformed.reserve(formula.size());
                    for (const Clause& source : formula) {
                        Clause target;
                        for (int variable = 0; variable < variable_count; ++variable) {
                            if (source.states[variable] == 0) {
                                continue;
                            }
                            target.states[new_position[variable]] = static_cast<std::int8_t>(
                                source.states[variable] * sign_flip[variable]
                            );
                            ++target.width;
                        }
                        transformed.push_back(std::move(target));
                    }
                    const std::string code = formula_code(transformed, variable_count);
                    if (!have_best || code < best) {
                        best = code;
                        have_best = true;
                    }
                }
            } while (std::next_permutation(outside.begin(), outside.end()));
        } while (std::next_permutation(inside.begin(), inside.end()));
    }

    if (!have_best) {
        throw std::logic_error("canonicalisation did not inspect an anchor");
    }
    return best;
}

struct ProfileResult {
    std::vector<int> widths;
    std::uint64_t normalised_solution_count = 0;
    std::uint64_t signed_orbit_count = 0;
    std::uint64_t search_nodes = 0;
    std::set<std::string> orbit_codes;
};

class ProfileEnumerator {
public:
    ProfileEnumerator(int variable_count, std::vector<int> widths)
        : variable_count_(variable_count),
          clause_count_(variable_count + 3),
          widths_(std::move(widths)),
          maximum_width_(widths_.back()),
          full_(full_cover(variable_count)) {
        std::array<std::int8_t, kMaximumVariables> anchor_states{};
        for (int variable = 0; variable < widths_.front(); ++variable) {
            anchor_states[variable] = 1;
        }
        anchor_ = make_clause(anchor_states, variable_count_);
        remaining_ = full_ ^ anchor_.cover;

        for (int width : widths_) {
            ++needed_[width];
        }
        --needed_[widths_.front()];

        for (int width = 2; width <= maximum_width_; ++width) {
            if (needed_[width] != 0) {
                candidates_[width] = candidate_clauses(
                    variable_count_,
                    width,
                    remaining_
                );
            }
        }
        for (
            int index = 0;
            index < static_cast<int>(candidates_[maximum_width_].size());
            ++index
        ) {
            Cover cover = candidates_[maximum_width_][index].cover;
            while (!empty(cover)) {
                const int point = first_point(cover);
                final_candidates_by_point_[point].push_back(index);
                clear_first_point(cover);
            }
        }

        chosen_.push_back(anchor_);
        update_occurrences(anchor_, 1);
    }

    ProfileResult run() {
        const int first_width = next_needed_width(2);
        if (first_width == maximum_width_) {
            enumerate_final_width(remaining_, needed_[maximum_width_]);
        } else {
            choose_width(
                first_width,
                0,
                needed_[first_width],
                remaining_
            );
        }

        ProfileResult result;
        result.widths = widths_;
        result.normalised_solution_count = normalised_codes_.size();
        result.search_nodes = search_nodes_;
        for (const std::vector<Clause>& formula : solutions_) {
            result.orbit_codes.insert(
                signed_canonical_code(formula, variable_count_)
            );
        }
        result.signed_orbit_count = result.orbit_codes.size();
        return result;
    }

private:
    int variable_count_;
    int clause_count_;
    std::vector<int> widths_;
    int maximum_width_;
    Cover full_{};
    Cover remaining_{};
    Clause anchor_{};
    std::array<int, kMaximumVariables + 1> needed_{};
    std::array<std::vector<Clause>, kMaximumVariables + 1> candidates_{};
    std::array<std::vector<int>, 128> final_candidates_by_point_{};
    std::array<int, 2 * kMaximumVariables> occurrence_counts_{};
    std::vector<Clause> chosen_;
    std::set<std::string> normalised_codes_;
    std::vector<std::vector<Clause>> solutions_;
    std::uint64_t search_nodes_ = 0;

    void update_occurrences(const Clause& clause, int delta) {
        for (int variable = 0; variable < variable_count_; ++variable) {
            if (clause.states[variable] == 0) {
                continue;
            }
            const int polarity = clause.states[variable] < 0 ? 1 : 0;
            occurrence_counts_[2 * variable + polarity] += delta;
        }
    }

    bool regularity_still_possible(int remaining_slots) const {
        for (int index = 0; index < 2 * variable_count_; ++index) {
            if (occurrence_counts_[index] + remaining_slots < 2) {
                return false;
            }
        }
        return true;
    }

    bool regularity_complete() const {
        for (int index = 0; index < 2 * variable_count_; ++index) {
            if (occurrence_counts_[index] < 2) {
                return false;
            }
        }
        return true;
    }

    int next_needed_width(int start) const {
        for (int width = start; width <= maximum_width_; ++width) {
            if (needed_[width] != 0) {
                return width;
            }
        }
        return maximum_width_ + 1;
    }

    void record_solution(Cover remaining) {
        if (!empty(remaining) || !regularity_complete()) {
            return;
        }
        const std::string code = formula_code(chosen_, variable_count_);
        if (normalised_codes_.insert(code).second) {
            solutions_.push_back(chosen_);
        }
    }

    void enumerate_final_width(Cover remaining, int clauses_left) {
        ++search_nodes_;
        if (clauses_left == 0) {
            record_solution(remaining);
            return;
        }
        if (empty(remaining) || !regularity_still_possible(clauses_left)) {
            return;
        }

        int selected_point = -1;
        int selected_count = std::numeric_limits<int>::max();
        Cover points = remaining;
        while (!empty(points)) {
            const int point = first_point(points);
            clear_first_point(points);
            int count = 0;
            for (int index : final_candidates_by_point_[point]) {
                if (subset_of(candidates_[maximum_width_][index].cover, remaining)) {
                    ++count;
                }
            }
            if (count < selected_count) {
                selected_count = count;
                selected_point = point;
                if (count <= 1) {
                    break;
                }
            }
        }
        if (selected_count == 0) {
            return;
        }

        for (int index : final_candidates_by_point_[selected_point]) {
            const Clause& clause = candidates_[maximum_width_][index];
            if (!subset_of(clause.cover, remaining)) {
                continue;
            }
            update_occurrences(clause, 1);
            chosen_.push_back(clause);
            enumerate_final_width(remaining ^ clause.cover, clauses_left - 1);
            chosen_.pop_back();
            update_occurrences(clause, -1);
        }
    }

    void choose_width(
        int width,
        int start_index,
        int clauses_left_at_width,
        Cover remaining
    ) {
        ++search_nodes_;
        int remaining_slots = 0;
        for (int candidate_width = width; candidate_width <= maximum_width_; ++candidate_width) {
            remaining_slots += needed_[candidate_width];
        }
        if (!regularity_still_possible(remaining_slots)) {
            return;
        }

        if (clauses_left_at_width == 0) {
            const int next_width = next_needed_width(width + 1);
            if (next_width > maximum_width_) {
                record_solution(remaining);
            } else if (next_width == maximum_width_) {
                enumerate_final_width(remaining, needed_[maximum_width_]);
            } else {
                choose_width(next_width, 0, needed_[next_width], remaining);
            }
            return;
        }

        const std::vector<Clause>& width_candidates = candidates_[width];
        for (
            int index = start_index;
            index < static_cast<int>(width_candidates.size());
            ++index
        ) {
            const Clause& clause = width_candidates[index];
            if (!subset_of(clause.cover, remaining)) {
                continue;
            }
            --needed_[width];
            update_occurrences(clause, 1);
            chosen_.push_back(clause);
            choose_width(
                width,
                index + 1,
                clauses_left_at_width - 1,
                remaining ^ clause.cover
            );
            chosen_.pop_back();
            update_occurrences(clause, -1);
            ++needed_[width];
        }
    }
};

void write_integer_array(std::ostream& output, const std::vector<int>& values) {
    output << '[';
    for (std::size_t index = 0; index < values.size(); ++index) {
        if (index != 0) {
            output << ',';
        }
        output << values[index];
    }
    output << ']';
}

void write_formula(
    std::ostream& output,
    const std::vector<std::vector<int>>& formula
) {
    output << '[';
    for (std::size_t clause_index = 0; clause_index < formula.size(); ++clause_index) {
        if (clause_index != 0) {
            output << ',';
        }
        write_integer_array(output, formula[clause_index]);
    }
    output << ']';
}

void write_json(
    std::ostream& output,
    const std::vector<std::pair<int, std::vector<ProfileResult>>>& domains
) {
    std::uint64_t total_orbits = 0;
    output << "{\n";
    output << "  \"schema_version\": 1,\n";
    output << "  \"experiment_id\": \"uhit-delta-three-kernel-census-v1\",\n";
    output << "  \"normalization\": {\n";
    output << "    \"anchor\": \"one minimum-width clause is fixed to positive variables 1..w\",\n";
    output << "    \"isomorphism_group\": \"signed variable permutations\",\n";
    output << "    \"search\": \"width-ordered exact subcube cover enumeration with an exact final-width cover\"\n";
    output << "  },\n";
    output << "  \"domains\": [\n";

    for (std::size_t domain_index = 0; domain_index < domains.size(); ++domain_index) {
        const int variable_count = domains[domain_index].first;
        const std::vector<ProfileResult>& profiles = domains[domain_index].second;
        std::uint64_t normalised_count = 0;
        std::set<std::string> orbit_codes;
        for (const ProfileResult& profile : profiles) {
            normalised_count += profile.normalised_solution_count;
            orbit_codes.insert(profile.orbit_codes.begin(), profile.orbit_codes.end());
        }
        total_orbits += orbit_codes.size();

        output << "    {\n";
        output << "      \"variable_count\": " << variable_count << ",\n";
        output << "      \"clause_count\": " << variable_count + 3 << ",\n";
        output << "      \"profile_count\": " << profiles.size() << ",\n";
        output << "      \"anchor_normalized_solution_count\": "
               << normalised_count << ",\n";
        output << "      \"signed_orbit_count\": " << orbit_codes.size() << ",\n";
        output << "      \"profiles\": [\n";
        for (std::size_t profile_index = 0; profile_index < profiles.size(); ++profile_index) {
            const ProfileResult& profile = profiles[profile_index];
            output << "        {\"widths\":";
            write_integer_array(output, profile.widths);
            output << ",\"anchor_normalized_solution_count\":"
                   << profile.normalised_solution_count;
            output << ",\"signed_orbit_count\":" << profile.signed_orbit_count;
            output << ",\"search_nodes\":" << profile.search_nodes << '}';
            if (profile_index + 1 != profiles.size()) {
                output << ',';
            }
            output << '\n';
        }
        output << "      ],\n";
        output << "      \"representatives\": [\n";
        std::size_t representative_index = 0;
        for (const std::string& code : orbit_codes) {
            output << "        ";
            write_formula(output, decode_formula_code(code, variable_count));
            if (++representative_index != orbit_codes.size()) {
                output << ',';
            }
            output << '\n';
        }
        output << "      ]\n";
        output << "    }";
        if (domain_index + 1 != domains.size()) {
            output << ',';
        }
        output << '\n';
    }

    output << "  ],\n";
    output << "  \"total_signed_orbit_count\": " << total_orbits << '\n';
    output << "}\n";
}

}  // namespace

int main(int argc, char** argv) {
    try {
        std::string output_path;
        int minimum_variables = 3;
        int maximum_variables = 7;
        for (int index = 1; index < argc; ++index) {
            const std::string argument = argv[index];
            if (argument == "--output" && index + 1 < argc) {
                output_path = argv[++index];
            } else if (argument == "--min-variable" && index + 1 < argc) {
                minimum_variables = std::atoi(argv[++index]);
            } else if (argument == "--max-variable" && index + 1 < argc) {
                maximum_variables = std::atoi(argv[++index]);
            } else {
                throw std::invalid_argument("unknown or incomplete command-line argument");
            }
        }
        if (
            minimum_variables < 3
            || maximum_variables > kMaximumVariables
            || minimum_variables > maximum_variables
        ) {
            throw std::invalid_argument("supported variable range is 3..7");
        }

        std::vector<std::pair<int, std::vector<ProfileResult>>> domains;
        for (int variable_count = minimum_variables;
             variable_count <= maximum_variables;
             ++variable_count) {
            std::vector<ProfileResult> profile_results;
            for (const std::vector<int>& profile : possible_profiles(variable_count)) {
                ProfileEnumerator enumerator(variable_count, profile);
                profile_results.push_back(enumerator.run());
            }
            domains.emplace_back(variable_count, std::move(profile_results));
        }

        if (output_path.empty()) {
            write_json(std::cout, domains);
        } else {
            std::ofstream output(output_path);
            if (!output) {
                throw std::runtime_error("could not open output file");
            }
            write_json(output, domains);
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "kernel_census: " << error.what() << '\n';
        return 2;
    }
}
