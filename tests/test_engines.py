import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from lean_explore_bench import engines
from lean_explore_bench.record import QueryRecord


def _record(identifier: str, query: str = "a query") -> QueryRecord:
    return QueryRecord(
        id=identifier,
        query=query,
        query_type="informal",
        variant="statement",
        source="declaration",
        library="mathlib",
        area="Algebra",
        target="T",
        judgments={"T": 3},
        group_id="T",
    )


def _body(request: urllib.request.Request) -> bytes:
    assert isinstance(request.data, bytes)
    return request.data


class Recorder:
    """Returns a canned body and records every request."""

    def __init__(self, body: Any) -> None:
        self.body = body
        self.requests: list[urllib.request.Request] = []

    def __call__(self, request: urllib.request.Request) -> bytes:
        self.requests.append(request)
        return json.dumps(self.body).encode()


def test_leanexplore_reads_result_names() -> None:
    fetch = Recorder({"results": [{"name": "A.b"}, {"name": "C.d"}, {"name": "E"}]})
    assert engines.LeanExplore(fetch=fetch).search("sum of evens", 2) == ["A.b", "C.d"]
    request = fetch.requests[0]
    assert request.full_url == (
        "https://www.leanexplore.com/api/v2/search?q=sum+of+evens&limit=2"
    )
    assert request.get_method() == "GET"
    assert request.get_header("User-agent") == engines.USER_AGENT


def test_leansearch_posts_the_query_and_joins_name_parts() -> None:
    fetch = Recorder([[{"result": {"name": ["Nat", "add_comm"]}}]])
    assert engines.LeanSearch(fetch=fetch).search("q", 5) == ["Nat.add_comm"]
    request = fetch.requests[0]
    assert request.get_method() == "POST"
    assert json.loads(_body(request)) == {"query": ["q"], "num_results": "5"}
    assert engines.LeanSearch(fetch=Recorder([])).search("q", 5) == []


def test_leanfinder_extracts_names_from_documentation_links() -> None:
    base = "https://leanprover-community.github.io/mathlib4_docs/find/?pattern="
    fetch = Recorder(
        {
            "results": [
                {"url": f"{base}Nat.add_comm#doc"},
                {"url": "https://example.org/other"},
                {"url": f"{base}Stream%27.map#doc"},
                {},
            ]
        }
    )
    found = engines.LeanFinder(fetch=fetch).search("q", 5)
    assert found == ["Nat.add_comm", "Stream'.map"]
    assert json.loads(_body(fetch.requests[0])) == {"inputs": "q", "top_k": 5}


def test_octosearch_posts_the_query_and_reads_hit_names() -> None:
    fetch = Recorder({"hits": [{"name": "A.b"}, {"name": "C.d"}, {"name": "E"}]})
    assert engines.OctoSearch(fetch=fetch).search("q", 2) == ["A.b", "C.d"]
    request = fetch.requests[0]
    assert request.full_url == "https://search.octo.axiomatic-ai.com/api/search"
    assert request.get_method() == "POST"
    assert json.loads(_body(request)) == {"query": "q", "top_k": 2}


def test_registry_and_base_engine() -> None:
    assert set(engines.ENGINES) == {
        "leanexplore",
        "leansearch",
        "leanfinder",
        "octosearch",
    }
    assert all(make().name == name for name, make in engines.ENGINES.items())
    with pytest.raises(NotImplementedError):
        engines.Engine().search("q", 1)


def test_http_fetch_reads_the_body(monkeypatch: pytest.MonkeyPatch) -> None:
    class Response:
        def __enter__(self) -> "Response":
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def read(self) -> bytes:
            return b"{}"

    seen: dict[str, Any] = {}

    def urlopen(request: urllib.request.Request, timeout: float) -> Response:
        seen["timeout"] = timeout
        return Response()

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    assert engines.http_fetch(urllib.request.Request("https://example.org")) == b"{}"
    assert seen["timeout"] == engines.TIMEOUT_SECONDS


def test_run_journals_resumes_and_retries_failures(tmp_path: Path) -> None:
    class Flaky(engines.Engine):
        def search(self, query: str, limit: int) -> list[str]:
            if query == "bad" and not healthy:
                raise urllib.error.URLError("down")
            return [f"hit for {query}"][:limit]

    journal = tmp_path / "runs" / "flaky.jsonl"
    records = [_record("q1", "good"), _record("q2", "bad")]
    pauses: list[float] = []
    ticks = iter(range(100))
    healthy = False
    assert engines.read_results(journal) == {}
    results = engines.run(
        Flaky(name="flaky", interval_seconds=0.5),
        records,
        journal,
        limit=3,
        pause=pauses.append,
        clock=lambda: float(next(ticks)),
    )
    assert results["q1"] == {
        "id": "q1",
        "limit": 3,
        "status": "ok",
        "documents": ["hit for good"],
        "latency_ms": 1000.0,
    }
    assert results["q2"]["status"] == "error" and results["q2"]["documents"] == []
    assert "down" in results["q2"]["error"]
    assert pauses == [0.5, 0.5]

    healthy = True
    results = engines.run(Flaky(name="flaky"), records, journal, pause=pauses.append)
    assert results["q2"]["status"] == "ok"
    assert len(pauses) == 3
    assert len(journal.read_text().splitlines()) == 3
    assert engines.read_results(journal) == results


def _corpus(path: Path) -> Path:
    import sqlite3

    rows = [
        ("Finset.sum_comm", "Mathlib.Algebra.BigOperators", "Swap two sums.", "x"),
        ("Nat.add_comm", "Mathlib.Init", "Addition commutes.", "theorem add_comm"),
        ("Real.sqrt_nonneg", "Mathlib.Analysis", None, "theorem sqrt_nonneg"),
        ("Other.sum_comm", "Elsewhere.Module", "Swap two sums.", "x"),
    ]
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE declarations (name TEXT, module TEXT, docstring TEXT, "
        "source_text TEXT)"
    )
    connection.executemany("INSERT INTO declarations VALUES (?, ?, ?, ?)", rows)
    connection.commit()
    connection.close()
    return path


def test_bm25_ranks_mathlib_declarations_by_name_parts_and_words(
    tmp_path: Path,
) -> None:
    from lean_explore_bench.engines.bm25 import BM25

    engine = BM25(corpus=_corpus(tmp_path / "lean_explore.db"))

    assert engine.name == "bm25" and engine.interval_seconds == 0.0
    assert engine.search("Nat.add_comm", 2)[0] == "Nat.add_comm"
    assert engine.search("swap two sums", 1) == ["Finset.sum_comm"]
    assert engine.search("sqrt", 3) == ["Real.sqrt_nonneg"]
    assert engine.search("zzz unknown", 3) == []
    assert "Other.sum_comm" not in engine.search("sum comm", 3)


def test_run_command_builds_bm25_from_a_corpus(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from lean_explore_bench import cli
    from lean_explore_bench.record import write_records

    record = QueryRecord(
        id="q1",
        query="addition commutes",
        query_type="prose",
        variant="prose",
        source="declaration",
        library="mathlib",
        area="Init",
        target="Nat.add_comm",
        judgments={"Nat.add_comm": 3},
        group_id="q1",
        split="test",
    )
    write_records(tmp_path / "queries.jsonl", [record])
    corpus = _corpus(tmp_path / "lean_explore.db")

    with pytest.raises(SystemExit, match="pass --corpus"):
        cli.main(["run", str(tmp_path), "--engine", "bm25"])
    cli.main(["run", str(tmp_path), "--engine", "bm25", "--corpus", str(corpus)])

    assert "bm25: 1 queries, 0 failed" in capsys.readouterr().out
    results = engines.read_results(tmp_path / "runs" / "bm25.jsonl")
    assert results["q1"]["documents"][0] == "Nat.add_comm"
