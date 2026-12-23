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
