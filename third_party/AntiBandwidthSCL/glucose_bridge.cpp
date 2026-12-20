#include "src/ladder_encoder.h"

#include <iostream>
#include <string>

namespace
{
    class ClauseStream final : public SATABP::ClauseContainer
    {
    public:
        explicit ClauseStream(SATABP::VarHandler &variables) : ClauseContainer(&variables) {}

    private:
        unsigned clause_count = 0;

        void do_add_clause(const SATABP::Clause &clause) override
        {
            for (int literal : clause)
                std::cout << literal << ' ';
            std::cout << "0\n";
            ++clause_count;
        }

        unsigned do_size() const override { return clause_count; }
        void do_clear() override { clause_count = 0; }
        void do_print_dimacs() const override {}
        void do_print_clauses() const override {}
    };
}

int main(int argc, char **argv)
{
    if (argc != 3)
    {
        std::cerr << "Usage: scl_clauses <width> <graph.rnd>\n";
        return 2;
    }

    std::ios::sync_with_stdio(false);
    SATABP::Graph graph(argv[2]);
    const auto width = std::stoul(argv[1]);
    if (width < 2 || width > graph.n)
    {
        std::cerr << "Width must be between 2 and the number of vertices.\n";
        return 2;
    }

    SATABP::VarHandler variables(1, graph.n);
    ClauseStream clauses(variables);
    SATABP::LadderEncoder encoder(&graph, &clauses, &variables);
    encoder.encode_antibandwidth(width, graph.edges);
    std::cout << "c ABP clause count " << clauses.size() << '\n';
    return std::cout ? 0 : 1;
}
