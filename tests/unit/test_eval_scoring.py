from evals.examples import EXAMPLES
from evals.scoring import passes
from taskflow.core.models import ChangeTask, NewTask, RejectTask, TaskDetails


def example_named(name):
    return next(each for each in EXAMPLES if each.name == name)


def score(name, changes):
    example = example_named(name)
    return passes(changes, example.known, example.expected)


def test_title_wording_and_name_case_do_not_matter():
    details = TaskDetails(title="Any wording", assignee="Ravi", due_date="2027-01-08")

    assert score("direct request with a date", [NewTask(details=details)])


def test_missing_and_extra_changes_fail():
    assert not score("task cancelled", [])
    assert not score("small talk", [RejectTask(task_id="T1")])


def test_change_that_changes_nothing_is_ignored():
    example = example_named("waiting task still open")
    unchanged = ChangeTask(task_id="T1", details=example.known[0].details)

    assert score("waiting task still open", [unchanged])
