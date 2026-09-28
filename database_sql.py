from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from database_provider import (
    POSTGRES,
    SQLITE_LOCAL,
    DatabaseProviderConfig,
    connect_database,
)


@dataclass(frozen=True)
class SqlDialect:
    backend: str
    parameter_token: str

    @property
    def is_sqlite(self) -> bool:
        return self.backend == SQLITE_LOCAL

    @property
    def is_postgres(self) -> bool:
        return self.backend == POSTGRES


def dialect_for(
    config: DatabaseProviderConfig,
) -> SqlDialect:
    return SqlDialect(
        backend=config.backend,
        parameter_token=config.parameter_token,
    )


def convert_qmark_sql(
    sql: str,
    config: DatabaseProviderConfig,
) -> str:
    if config.backend == SQLITE_LOCAL:
        return sql

    if config.backend != POSTGRES:
        raise RuntimeError(
            f"UNSUPPORTED_DATABASE_BACKEND:{config.backend}"
        )

    out: list[str] = []
    in_single = False
    in_double = False
    i = 0

    while i < len(sql):
        ch = sql[i]

        if ch == "'" and not in_double:
            if in_single and i + 1 < len(sql) and sql[i + 1] == "'":
                out.extend(["'", "'"])
                i += 2
                continue
            in_single = not in_single
            out.append(ch)
            i += 1
            continue

        if ch == '"' and not in_single:
            in_double = not in_double
            out.append(ch)
            i += 1
            continue

        if ch == "?" and not in_single and not in_double:
            out.append("%s")
        else:
            out.append(ch)

        i += 1

    return "".join(out)


class StoreDatabaseSession:
    def __init__(
        self,
        config: DatabaseProviderConfig,
        **connect_kwargs: Any,
    ) -> None:
        self.config = config
        self.dialect = dialect_for(config)
        self.connection = connect_database(
            config,
            **connect_kwargs,
        )

    def execute(
        self,
        sql: str,
        parameters: Sequence[Any] | Mapping[str, Any] = (),
    ) -> Any:
        statement = convert_qmark_sql(
            sql,
            self.config,
        )
        return self.connection.execute(
            statement,
            parameters,
        )

    def executemany(
        self,
        sql: str,
        parameter_sets: Iterable[Sequence[Any]],
    ) -> Any:
        statement = convert_qmark_sql(
            sql,
            self.config,
        )
        return self.connection.executemany(
            statement,
            parameter_sets,
        )

    def commit(self) -> None:
        self.connection.commit()

    def rollback(self) -> None:
        self.connection.rollback()

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "StoreDatabaseSession":
        return self

    def __exit__(
        self,
        exc_type: Any,
        exc: Any,
        traceback: Any,
    ) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        self.close()
