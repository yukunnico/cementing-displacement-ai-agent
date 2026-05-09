from cementing_agent.config import load_case, validate_case
from cementing_agent.solver import AnnulusD2DGASolver


def test_solver_runs_h101_demo():
    case = load_case("examples/h101_tail_liner.yaml")
    warnings = validate_case(case)
    result = AnnulusD2DGASolver(case).run()
    assert isinstance(warnings, list)
    assert 0 < result.metadata["final_efficiency"] <= 1
    assert result.final_cement.shape == (case.simulation.n_phi, case.simulation.n_depth)
