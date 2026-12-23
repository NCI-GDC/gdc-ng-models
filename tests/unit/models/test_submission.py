from sqlalchemy.dialects import postgresql

from gdc_ng_models.models import submission


def test__transaction_log_project_id__matches_expression_index() -> None:
    """DEV-4593 make sure that the constructed query will use an index
    that skips full table scans.

    Previously, this code would return a function which could
    not be used by the postgres planner to match an index,
    so it ended up using the created_datetime index and doing a nearly
    a full table scan for each old project that had not submitted records
    in a long time.

       ```
       def project_id(cls):
           return func.concat(cls.program, "-", cls.project)
       ```
    """
    index = next(
        idx
        for idx in submission.TransactionLog.__table__.indexes
        if idx.name == "transaction_logs_project_id_idx2"
    )

    def render(expression) -> str:
        return str(
            expression.compile(
                dialect=postgresql.dialect(),
                compile_kwargs={"literal_binds": True},
            )
        )

    assert render(submission.TransactionLog.project_id) == render(index.expressions[0])
    assert "||" in render(submission.TransactionLog.project_id)


def test__transaction_log__project_id_created_index_matches_latest_log_query() -> None:
    """DEV-4593 This allows each project in the display to get the 'Last Updated' time quickly.

    The composite index must lead with the `project_id` expression and sort
    by `created_datetime DESC` so `ORDER BY created_datetime DESC LIMIT 1` is
    served by a single index probe.

    """
    index = next(
        idx
        for idx in submission.TransactionLog.__table__.indexes
        if idx.name == "transaction_logs_project_id_created_idx"
    )

    def render(expression) -> str:
        return str(
            expression.compile(
                dialect=postgresql.dialect(),
                compile_kwargs={"literal_binds": True},
            )
        )

    project_id_expr, created_expr = index.expressions
    assert render(project_id_expr) == render(submission.TransactionLog.project_id)
    assert render(created_expr) == "transaction_logs.created_datetime DESC"
