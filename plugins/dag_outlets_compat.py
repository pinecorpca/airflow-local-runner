"""
MWAA compatibility: AWS MWAA 2.10.3 may support outlets= on the @dag decorator
while upstream Apache Airflow 2.10.3 does not. This plugin monkey-patches the dag decorator
to accept that kwarg and set dag.outlets so DAGs parse and run correctly.
"""
from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

from airflow.plugins_manager import AirflowPlugin
from airflow.models.dag import DAG


def _patch_dag_decorator() -> None:
    from airflow.decorators import dag as _orig_dag

    _orig_sig = inspect.signature(_orig_dag)

    @functools.wraps(_orig_dag)
    def _wrapped_dag(
        *args: Any,
        outlets: list | None = None,
        **kwargs: Any,
    ) -> Callable:
        inner_wrapper = _orig_dag(*args, **kwargs)

        if not outlets:
            return inner_wrapper

        outlets_list = list(outlets)

        def _outer(f: Callable) -> Callable[..., DAG]:
            inner_factory = inner_wrapper(f)

            def _wrapped_factory(*fargs: Any, **fkwargs: Any) -> DAG:
                dag_obj = inner_factory(*fargs, **fkwargs)
                dag_obj.outlets = outlets_list
                return dag_obj

            return _wrapped_factory

        return _outer

    try:
        _wrapped_dag.__signature__ = _orig_sig.replace(
            parameters=(
                list(_orig_sig.parameters.values())
                + [inspect.Parameter("outlets", inspect.Parameter.KEYWORD_ONLY, default=None)]
            )
        )
    except (ValueError, TypeError):
        pass
    import airflow.decorators
    airflow.decorators.dag = _wrapped_dag
    import airflow.models.dag as _dag_module
    _dag_module.dag = _wrapped_dag


_patch_dag_decorator()


class DagOutletsCompatPlugin(AirflowPlugin):
    """Loads the @dag(outlets=...) compatibility patch."""
    name = "dag_outlets_compat"
