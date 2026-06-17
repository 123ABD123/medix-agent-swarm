"""
Test whether the local Milvus Lite RAG database is usable.

This script checks the actual system paths that use knowledge/data/milvus_lite.db:
1. Direct pymilvus MilvusClient access
2. knowledge.milvus_kb.MedicalKnowledgeBase initialization/search/count
3. research.deep_research_workflow knowledge-base access

It does not import documents and does not call any network search or LLM API.
"""
import argparse
import asyncio
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "knowledge" / "data" / "milvus_lite.db"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "STModel" / "bge-small-zh-v1.5"
COLLECTION_NAME = "medical_knowledge"

sys.path.insert(0, str(PROJECT_ROOT))


CheckResult = Tuple[str, bool, str]


def ok(name: str, message: str) -> CheckResult:
    return name, True, message


def fail(name: str, message: str) -> CheckResult:
    return name, False, message


def run_check(name: str, fn: Callable[[], str]) -> CheckResult:
    try:
        return ok(name, fn())
    except Exception as exc:
        return fail(name, f"{type(exc).__name__}: {exc}")


def describe_hit(hit: Dict[str, Any]) -> str:
    metadata = hit.get("metadata") or {}
    disease = metadata.get("disease", "N/A")
    doc_type = metadata.get("type", "N/A")
    score = hit.get("score", 0)
    content = (hit.get("content") or "").replace("\n", " ")[:80]
    return f"type={doc_type}, disease={disease}, score={score:.4f}, content={content}"


def check_paths(db_path: Path, model_path: Path) -> str:
    messages = []

    if not model_path.exists():
        raise FileNotFoundError(f"local embedding model not found: {model_path}")
    messages.append(f"model exists: {model_path}")

    if not db_path.exists():
        raise FileNotFoundError(f"Milvus Lite path not found: {db_path}")

    if db_path.is_file():
        messages.append(f"db path exists as regular file: {db_path}")
    elif db_path.is_dir():
        messages.append(f"db path exists as directory: {db_path}")
    else:
        raise RuntimeError(f"Milvus Lite path is neither file nor directory: {db_path}")

    return "; ".join(messages)


def check_direct_milvus_client(db_path: Path) -> str:
    from pymilvus import MilvusClient

    client = MilvusClient(str(db_path))
    collections = client.list_collections()
    if COLLECTION_NAME not in collections:
        raise RuntimeError(
            f"collection '{COLLECTION_NAME}' not found; available collections: {collections}"
        )
    return f"opened db and found collection '{COLLECTION_NAME}'"


def check_medical_kb(db_path: Path, model_path: Path) -> str:
    from knowledge.milvus_kb import MedicalKnowledgeBase

    MedicalKnowledgeBase._instance = None
    kb = MedicalKnowledgeBase(db_path=str(db_path), embedding_model=str(model_path))

    messages = []
    count = kb.count_documents()
    messages.append(f"count_documents={count}")

    test_cases = [
        ("血压高怎么办", "lifestyle"),
        ("糖尿病编码", "disease_classification"),
        ("高血压治疗指南", "clinical_guideline"),
        ("糖尿病怎么治疗", None),
    ]

    for query, filter_type in test_cases:
        results = kb.search(query, top_k=2, filter_type=filter_type)
        if not results:
            raise RuntimeError(f"no search results for query={query!r}, filter_type={filter_type!r}")
        messages.append(f"{query!r} -> {describe_hit(results[0])}")

    return " | ".join(messages)


async def check_deep_research_workflow(db_path: Path, model_path: Path) -> str:
    from knowledge.milvus_kb import MedicalKnowledgeBase
    import research.deep_research_workflow as workflow_module

    MedicalKnowledgeBase._instance = None
    workflow_module._kb_instance = MedicalKnowledgeBase(
        db_path=str(db_path),
        embedding_model=str(model_path),
    )

    kb = workflow_module.get_knowledge_base()
    if kb is not workflow_module._kb_instance:
        raise RuntimeError("get_knowledge_base did not return the shared Milvus instance")

    workflow = workflow_module.DeepResearchWorkflow.__new__(workflow_module.DeepResearchWorkflow)
    workflow.knowledge_base = kb

    results = await workflow._search_milvus("高血压生活方式管理", top_k=2)
    if not results:
        raise RuntimeError("DeepResearchWorkflow._search_milvus returned no results")

    return f"_search_milvus returned {len(results)} result(s): {describe_hit(results[0])}"


def print_usage_summary() -> None:
    print("Covered system usage:")
    print("  - knowledge/scripts/import_hardcoded_data.py: imports txt documents through MedicalKnowledgeBase.add_documents")
    print("  - knowledge/milvus_kb.py: opens MilvusClient, counts, and searches collection medical_knowledge")
    print("  - research/deep_research_workflow.py: reuses MedicalKnowledgeBase via get_knowledge_base and _search_milvus")
    print("Not covered:")
    print("  - research/knowledge_base.py uses Qdrant, not knowledge/data/milvus_lite.db")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(description="Test local Milvus Lite RAG database usability.")
    parser.add_argument("--db-path", default=str(DEFAULT_DB_PATH), help="Milvus Lite database path")
    parser.add_argument("--model-path", default=str(DEFAULT_MODEL_PATH), help="Local sentence-transformer model path")
    args = parser.parse_args()

    db_path = Path(args.db_path).resolve()
    model_path = Path(args.model_path).resolve()

    print_usage_summary()
    print(f"DB path: {db_path}")
    print(f"Model path: {model_path}")
    print()

    results: List[CheckResult] = []
    path_result = run_check("paths", lambda: check_paths(db_path, model_path))
    results.append(path_result)

    if path_result[1]:
        results.append(run_check("direct MilvusClient", lambda: check_direct_milvus_client(db_path)))
        results.append(run_check("MedicalKnowledgeBase RAG search", lambda: check_medical_kb(db_path, model_path)))

        async_result = run_check(
            "DeepResearchWorkflow Milvus search",
            lambda: asyncio.run(check_deep_research_workflow(db_path, model_path)),
        )
        results.append(async_result)
    else:
        results.append(fail("direct MilvusClient", "skipped because path check failed"))
        results.append(fail("MedicalKnowledgeBase RAG search", "skipped because path check failed"))
        results.append(fail("DeepResearchWorkflow Milvus search", "skipped because path check failed"))

    print("Results:")
    failed = False
    for name, passed, message in results:
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}: {message}")
        failed = failed or not passed

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
