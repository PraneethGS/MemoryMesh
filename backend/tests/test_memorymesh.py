from datetime import date, timedelta
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, Memory, Source, Decision, Dependency, EntityAlias, AuditEvent, Telemetry, upgrade_sqlite_telemetry_schema
from app.main import app, db_session, confidence_for
import app.main as api

engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
TestingSession=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
Base.metadata.create_all(engine)
def override_db():
    db=TestingSession()
    try: yield db
    finally: db.close()
app.dependency_overrides[db_session]=override_db
client=TestClient(app)
@pytest.fixture(autouse=True)
def clean_db(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    def block_real_gemini(*args, **kwargs):
        pytest.fail("Gemini calls must use a mock")

    monkeypatch.setattr("google.genai.Client", block_real_gemini)

    with TestingSession() as db:
        for table in (
            Telemetry, AuditEvent, EntityAlias,
            Dependency, Decision, Memory, Source
        ):
            db.execute(delete(table))
        db.commit()

def post(subject="Server A",predicate="Python version",value="3.10",**kw):
    body={"subject":subject,"predicate":predicate,"value":value,"context":kw.pop("context","Production"),"source_id":kw.pop("source_id","test:source"),"source_type":kw.pop("source_type","test"),"source_reliability":kw.pop("source_reliability",.9),**kw}
    return client.post("/memories/structured",json=body)

def test_add_and_exact_duplicate_reinforces_provenance():
    a=post(); b=post(source_id="test:second")
    assert a.status_code==200 and a.json()["decision"]=="ADD"
    assert b.json()["decision"]=="REINFORCE"
    assert len(client.get("/memories").json())==1
    assert len(client.get("/memories").json()[0]["supporting_sources"])==2

def test_explicit_upgrade_preserves_historical_validity():
    post(valid_from="2026-01-01")
    r=client.post("/memories/structured",json={"subject":"Server A","predicate":"Python version","value":"3.12","context":"Production","source_id":"change:1","source_type":"ticket","source_reliability":.95,"valid_from":"2026-12-01","event_type":"upgrade"})
    assert r.json()["decision"]=="REPLACE"
    june=client.get("/query",params={"q":"Server A Python version","as_of":"2026-06-01"}).json()
    december=client.get("/query",params={"q":"Server A Python version","as_of":"2026-12-05"}).json()
    assert any(m["value"]=="3.10" for m in june["memories"])
    assert any(m["value"]=="3.12" for m in december["memories"])
    assert any(m["status"]=="historical" for m in client.get("/memories").json())

def test_explicit_correction_modifies_and_preserves_previous_claim():
    post(value="3.10",valid_from="2026-01-01")
    r=client.post("/memories/structured",json={"subject":"Server A","predicate":"Python version","value":"3.12","context":"Production","source_id":"correction","source_type":"signed correction","source_reliability":.9,"valid_from":"2026-02-01","explicit_correction":True})
    assert r.json()["decision"]=="MODIFY"
    assert any(m["value"]=="3.10" and m["status"]=="historical" for m in client.get("/memories").json())

def test_contexts_coexist_and_do_not_conflict():
    post(context="Production",value="3.12")
    r=post(context="Development",value="3.10",source_id="dev:1")
    assert r.json()["decision"]=="COEXIST"
    q=client.get("/query",params={"q":"Server A Python version","context":"Development"}).json()
    assert q["memories"] and all(m["context"]=="Development" for m in q["memories"])

def test_multi_valued_relationship_values_coexist():
    post(predicate="owner",value="Platform Team")
    r=post(predicate="owner",value="Infrastructure Team",source_id="owner:2")
    assert r.json()["decision"]=="COEXIST"

def test_equal_reliability_conflict_disputed():
    post(value="3.10",valid_from="2026-01-01")
    r=post(value="3.12",source_id="test:other",valid_from="2026-01-01")
    assert r.json()["decision"]=="DISPUTE"
    assert client.get("/conflicts").json()


def test_dispute_reduces_both_confidence_scores_and_exposes_factors():
    reliability=.82
    post(value="3.10",source_reliability=reliability,valid_from="2026-01-01")
    post(value="3.12",source_id="test:other",source_reliability=reliability,valid_from="2026-01-01")
    memories=client.get("/memories").json()
    expected=confidence_for(reliability,contradiction=.5)
    assert len(memories)==2 and all(m["status"]=="disputed" and m["confidence"]==expected for m in memories)
    assert all(m["confidence_factors"]["contradiction_input"]==.5 for m in memories)
    assert all("not a calibrated probability" in m["confidence_factors"]["interpretation"] for m in memories)

def test_conflict_center_lists_resolved_and_unresolved_outcomes():
    post(value="3.10",valid_from="2026-01-01")
    client.post("/memories/structured",json={"subject":"Server A","predicate":"Python version","value":"3.12","context":"Production","source_id":"ticket","source_type":"ticket","source_reliability":.95,"valid_from":"2026-12-01","event_type":"upgrade"})
    assert any(c["decision"]=="REPLACE" and c["resolved"] for c in client.get("/conflicts?resolved=true").json())
    assert client.get("/conflicts?resolved=false").json()==[]

def test_low_reliability_claim_rejected_and_preserved():
    post(value="3.12",valid_from="2026-01-01")
    r=post(value="3.8",source_id="chat:weak",source_reliability=.1,valid_from="2026-01-01")
    assert r.json()["decision"]=="REJECT"
    assert any(m["status"]=="rejected" for m in client.get("/memories").json())

def test_late_old_fact_does_not_replace_newer_state():
    post(value="3.12",valid_from="2026-12-01",source_id="change",source_type="ticket")
    r=post(value="3.10",valid_from="2026-01-01",source_id="archive",source_type="archive")
    assert r.json()["decision"]=="COEXIST"
    assert any(m["value"]=="3.12" and m["status"]=="active" for m in client.get("/memories").json())

def test_future_effective_not_returned_before_effective_date():
    post(value="3.12",valid_from="2030-01-01",source_id="schedule")
    q=client.get("/query",params={"q":"Server A Python version","as_of":"2028-01-01"}).json()
    assert q["memories"]==[]

def test_successive_future_versions_preserve_each_effective_interval():
    post(value="3.10",valid_from="2026-01-01",source_id="version:1")
    post(value="3.12",valid_from="2030-01-01",event_type="upgrade",source_id="version:2",source_reliability=.95)
    post(value="3.13",valid_from="2032-01-01",event_type="upgrade",source_id="version:3",source_reliability=.96)
    def version_at(day):
        result=client.get("/query",params={"q":"Server A Python version","context":"Production","as_of":day}).json()
        return result["memories"][0]["value"] if result["memories"] else None
    assert [version_at(day) for day in ("2029-12-31","2030-01-01","2031-12-31","2032-01-01")]==["3.10","3.12","3.12","3.13"]

def test_missing_source_reliability_uses_documented_default():
    response=client.post("/memories/structured",json={"subject":"Server A","predicate":"Python version","value":"3.12","context":"Production","source_id":"source:unknown-reliability"})
    assert response.status_code==200
    memory=response.json()["memory"]
    assert memory["source_reliability"]==.7
    assert memory["confidence_factors"]["recorded_source_reliability"]==.7

def test_invalid_interval_rejected():
    r=post(valid_from="2026-12-10",valid_until="2026-12-01")
    assert r.status_code==422

def test_confidence_scores_are_bounded():
    assert 0<=confidence_for(0,contradiction=2)<=1
    assert confidence_for(1,extraction=5,independent=10)==1


def test_repeated_same_source_cannot_inflate_reliability_or_confidence():
    first=post(source_id="stable:source",source_reliability=.4)
    initial=first.json()["memory"]["confidence"]
    repeat=post(source_id="stable:source",source_reliability=.99)
    assert repeat.json()["decision"]=="REINFORCE"
    stored=client.get("/memories").json()[0]
    assert stored["source_reliability"]==.4
    assert stored["confidence"]==initial
    assert stored["supporting_sources"]==["stable:source"]


def test_independent_sources_increase_confidence_only_to_the_documented_cap():
    post(source_id="independent:a",source_reliability=.8)
    first=client.get("/memories").json()[0]["confidence"]
    post(source_id="independent:a",source_reliability=.8)
    same_source=client.get("/memories").json()[0]["confidence"]
    post(source_id="independent:b",source_reliability=.8)
    second=client.get("/memories").json()[0]["confidence"]
    post(source_id="independent:c",source_reliability=.8)
    capped=client.get("/memories").json()[0]["confidence"]
    post(source_id="independent:d",source_reliability=.8)
    assert same_source==first and second>first and capped>second
    assert client.get("/memories").json()[0]["confidence"]==capped
    assert 0<=capped<=1


def test_validity_interval_boundaries_are_inclusive():
    post(value="3.10",valid_from="2026-01-01",valid_until="2026-06-30")
    at_start=client.get("/query",params={"q":"Server A Python version","as_of":"2026-01-01"}).json()
    at_end=client.get("/query",params={"q":"Server A Python version","as_of":"2026-06-30"}).json()
    after=client.get("/query",params={"q":"Server A Python version","as_of":"2026-07-01"}).json()
    assert any(m["value"]=="3.10" for m in at_start["memories"])
    assert any(m["value"]=="3.10" for m in at_end["memories"])
    assert not any(m["value"]=="3.10" for m in after["memories"])


def test_dependency_cycles_are_safe_and_graph_edges_match_stored_dependencies():
    client.post("/dependencies",json={"dependent_subject":"Application A","required_subject":"Application B","required_predicate":"version","required_value":"2","context":"Production"})
    client.post("/dependencies",json={"dependent_subject":"Application B","required_subject":"Application A","required_predicate":"version","required_value":"1","context":"Production"})
    deps=client.get("/dependencies").json(); graph=client.get("/graph").json()
    dependency_edges=[e for e in graph["edges"] if e["label"]=="DEPENDS_ON"]
    assert len(deps)==2 and len(dependency_edges)==2
    assert all(e["source"] in {n["id"] for n in graph["nodes"]} and e["target"] in {n["id"] for n in graph["nodes"]} for e in dependency_edges)


def test_graph_claim_relationships_respect_context_time_and_single_direction():
    old=post(subject="Server A",value="3.10",context="Production",valid_from="2026-01-01").json()["memory"]
    new=post(subject="Server A",value="3.12",context="Production",valid_from="2026-12-01",event_type="upgrade",source_id="graph:upgrade",source_reliability=.95).json()["memory"]
    dev=post(subject="Server A",value="3.11",context="Development",valid_from="2026-03-01",source_id="graph:dev").json()["memory"]
    owner_a=post(subject="Server A",predicate="owner",value="Platform Team",context="Organization",source_id="graph:owner-a").json()["memory"]
    owner_b=post(subject="Server A",predicate="owner",value="Infrastructure Team",context="Organization",source_id="graph:owner-b").json()["memory"]
    dispute_a=post(subject="Server B",value="3.10",source_id="graph:dispute-a").json()["memory"]
    dispute_b=post(subject="Server B",value="3.12",source_id="graph:dispute-b").json()["memory"]
    graph=client.get("/graph").json()
    relations=[edge for edge in graph["edges"] if edge["label"] in ("CONTRADICTS","SUPERSEDES")]
    by_id={node["id"]:node["data"] for node in graph["nodes"] if node["type"]=="fact"}
    def edges_between(left,right):
        pair={"fact:"+left,"fact:"+right}
        return [edge for edge in relations if {edge["source"],edge["target"]}==pair]
    assert [(edge["label"],edge["source"],edge["target"]) for edge in edges_between(old["id"],new["id"])]==[("SUPERSEDES","fact:"+new["id"],"fact:"+old["id"])]
    assert edges_between(old["id"],dev["id"])==[]
    assert edges_between(owner_a["id"],owner_b["id"])==[]
    assert [(edge["label"],edge["source"],edge["target"]) for edge in edges_between(dispute_a["id"],dispute_b["id"]) ]==[("CONTRADICTS","fact:"+dispute_b["id"],"fact:"+dispute_a["id"])]
    assert all(edge["source"] in by_id and edge["target"] in by_id for edge in relations)


def test_legacy_sqlite_telemetry_schema_upgrades_additively():
    legacy=create_engine("sqlite://")
    try:
        with legacy.begin() as connection:
            connection.exec_driver_sql("CREATE TABLE telemetry (id VARCHAR PRIMARY KEY, provider VARCHAR, model VARCHAR, mode VARCHAR, duration_ms FLOAT, success BOOLEAN, input_tokens INTEGER, output_tokens INTEGER, created_at DATETIME)")
        upgrade_sqlite_telemetry_schema(legacy)
        with legacy.connect() as connection:
            columns={row[1] for row in connection.exec_driver_sql("PRAGMA table_info(telemetry)")}
        assert {"total_tokens","error_category"}.issubset(columns)
    finally:
        legacy.dispose()


def test_memory_list_limit_and_offset_are_bounded_and_stable():
    for index in range(5): post(subject=f"Server {index}",value="3.12",source_id=f"page:{index}")
    first=client.get("/memories",params={"limit":2,"offset":0}).json()
    second=client.get("/memories",params={"limit":2,"offset":2}).json()
    repeated=client.get("/memories",params={"limit":2,"offset":0}).json()
    assert len(first)==2 and len(second)==2
    assert {m["id"] for m in first}.isdisjoint({m["id"] for m in second})
    assert [m["id"] for m in first]==[m["id"] for m in repeated]
    assert client.get("/memories",params={"limit":501}).status_code==422


def test_other_list_endpoints_accept_bounded_limits():
    for index in range(3):
        post(subject=f"Server {index}",value="3.12",source_id=f"page-source:{index}")
        client.post("/dependencies",json={"dependent_subject":f"App {index}","required_subject":f"Server {index}","required_predicate":"Python version","required_value":"3.12","context":"Production"})
    post(subject="Disputed Server",value="3.10",source_id="dispute:a",valid_from="2026-01-01")
    post(subject="Disputed Server",value="3.12",source_id="dispute:b",valid_from="2026-01-01")
    with TestingSession() as db:
        for index in range(3): db.add(Telemetry(id=f"page-telemetry:{index}",provider="Google Gemini",model="test",mode="answer",duration_ms=1,success=True))
        db.commit()
    assert len(client.get("/sources",params={"limit":1}).json())==1
    assert len(client.get("/dependencies",params={"limit":1}).json())==1
    assert len(client.get("/conflicts",params={"limit":1}).json())==1
    graph=client.get("/graph",params={"limit":1}).json()
    assert sum(node["type"]=="fact" for node in graph["nodes"])<=1
    assert sum(edge["label"]=="DEPENDS_ON" for edge in graph["edges"])<=1
    assert len(client.get("/audit",params={"limit":1}).json())==1
    telemetry=client.get("/telemetry",params={"limit":1}).json()
    assert len(telemetry["records"])==1 and telemetry["count"]>=3
    assert client.get("/telemetry",params={"limit":501}).status_code==422
    assert client.get("/graph",params={"limit":501}).status_code==422
    assert client.get("/sources",params={"limit":501}).status_code==422

def test_query_empty_and_health():
    assert client.get("/health").json()["status"]=="ok"
    assert client.get("/query",params={"q":"Unknown entity fact"}).json()["memories"]==[]

def test_explicit_entity_query_excludes_unrelated_matches():
    post(subject="Server A",value="3.12",valid_from="2026-01-01")
    post(subject="Server B",value="3.12",source_id="test:server-b",valid_from="2026-01-01")
    result=client.get("/query",params={"q":"Which Python version does Server A use?","context":"Production"}).json()
    assert result["memories"] and all(m["subject"]=="Server A" for m in result["memories"])

def test_explicit_predicate_query_excludes_unrelated_same_entity_claims():
    post(subject="Server A",predicate="Python version",value="3.12",valid_from="2026-01-01")
    post(subject="Server A",predicate="owner",value="Platform Team",context="Organization",source_id="test:owner")
    result=client.get("/query",params={"q":"Which Python version does Server A currently use?"}).json()
    assert result["memories"] and all(m["predicate"]=="Python version" for m in result["memories"])

def test_graph_dependency_and_change_review_without_failure_claim():
    client.post("/dependencies",json={"dependent_subject":"Application B","required_subject":"Server A","required_predicate":"Python version","required_value":"3.10","context":"Production"})
    post(value="3.10",valid_from="2026-01-01")
    client.post("/memories/structured",json={"subject":"Server A","predicate":"Python version","value":"3.12","context":"Production","source_id":"ticket","source_type":"ticket","source_reliability":.98,"valid_from":"2026-12-01","event_type":"upgrade"})
    deps=client.get("/dependencies").json()
    assert deps[0]["status"]=="review" and "no failure is inferred" in deps[0]["explanation"]
    graph=client.get("/graph").json()
    assert any(e["label"]=="DEPENDS_ON" for e in graph["edges"])

def test_dependency_added_after_host_change_is_marked_for_review():
    post(value="3.12",valid_from="2026-01-01")
    r=client.post("/dependencies",json={"dependent_subject":"Application B","required_subject":"Server A","required_predicate":"Python version","required_value":"3.10","context":"Production"})
    assert r.json()["status"]=="review"
    assert "no failure is inferred" in r.json()["explanation"]

def test_unstructured_extract_and_invalid_input():
    r=client.post("/ingest",json={"text":"Production Server X uses Python 3.11 on 2026-11-01","context":"Production"})
    assert r.status_code==200 and r.json()["extraction_mode"]=="deterministic"
    assert r.json()["memory"]["value"]=="3.11"
    bad=client.post("/ingest",json={"text":"unmatched unsupported text"})
    assert bad.status_code==422

def test_demo_loader_is_idempotent():
    first=client.post("/demo/load").json(); second=client.post("/demo/load").json()
    assert first["status"]=="loaded" and first["synthetic"] is True
    assert second["status"]=="already_loaded"

def test_sqlite_persistence_survives_engine_reopen(tmp_path):
    path=tmp_path/"persist.db"; url=f"sqlite:///{path}"
    first_engine=create_engine(url);Base.metadata.create_all(first_engine);first_session=sessionmaker(bind=first_engine)()
    first_session.add(Source(id="persist:source",name="test",source_type="test",reliability=.8))
    first_session.flush()
    first_session.add(Memory(id="persist:memory",subject="Server P",predicate="Python version",value="3.12",context="Production",source_id="persist:source",source_type="test",source_reliability=.8,confidence=.8,status="active",version=1))
    first_session.commit();first_session.close();first_engine.dispose()
    reopened=create_engine(url);check=sessionmaker(bind=reopened)()
    assert check.scalar(select(Memory.value).where(Memory.id=="persist:memory"))=="3.12"
    check.close();reopened.dispose()


def test_malformed_validity_dates_are_rejected_without_writes():
    response=client.post("/memories/structured",json={"subject":"Server A","predicate":"Python version","value":"3.12","valid_from":"2026-13-01"})
    assert response.status_code==422
    with TestingSession() as db:
        assert db.scalar(select(Memory.id)) is None
        assert db.scalar(select(Source.id)) is None


def test_malformed_embedded_and_as_of_dates_return_422():
    embedded=client.post("/ingest",json={"text":"Server A uses Python 3.12 effective 2026-13-01","context":"Production"})
    assert embedded.status_code==422
    get_query=client.get("/query",params={"q":"Server A Python version","as_of":"2026-13-01"})
    post_query=client.post("/query",json={"q":"Server A Python version","as_of":"2026-13-01"})
    assert get_query.status_code==422 and post_query.status_code==422


def test_deterministic_extraction_does_not_assert_negated_fact():
    response=client.post("/ingest",json={"text":"Server A does not use Python 3.10","context":"Production"})
    assert response.status_code==422
    assert client.get("/memories").json()==[]


def test_general_context_does_not_conflict_with_specific_context():
    post(context="General",value="3.10")
    result=post(context="Production",value="3.12",source_id="prod:1")
    assert result.json()["decision"]=="COEXIST"
    query=client.get("/query",params={"q":"Server A Python version","context":"Production"}).json()
    assert query["memories"] and all(m["context"]=="Production" for m in query["memories"])


def test_future_replacement_keeps_current_fact_active_until_effective_date():
    today=date.today()
    post(value="3.10",valid_from=(today-timedelta(days=30)).isoformat())
    future=(today+timedelta(days=10)).isoformat()
    response=post(value="3.12",source_id="future:upgrade",valid_from=future,event_type="upgrade")
    assert response.json()["decision"]=="REPLACE"
    memories=client.get("/memories").json()
    assert any(m["value"]=="3.10" and m["status"]=="active" for m in memories)
    current=client.get("/query",params={"q":"Server A Python version"}).json()
    assert any(m["value"]=="3.10" for m in current["memories"])
    future_result=client.get("/query",params={"q":"Server A Python version","as_of":future}).json()
    assert any(m["value"]=="3.12" for m in future_result["memories"])


def test_sqlite_foreign_keys_reject_orphan_memory_sources():
    test_engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(test_engine)
    Session=sessionmaker(bind=test_engine)
    try:
        with Session() as db:
            db.add(Memory(id="orphan",subject="Server A",predicate="Python version",value="3.12",source_id="missing:source",source_type="test",source_reliability=.8,confidence=.8,status="active",version=1))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
    finally:
        test_engine.dispose()


def install_fake_genai(monkeypatch,response=None,error=None):
    captured={}
    class FakeModels:
        def generate_content(self,**kwargs):
            captured["request"]=kwargs
            if error: raise error
            return response
    class FakeClient:
        def __init__(self,**kwargs): captured["client"]=kwargs; self.models=FakeModels()
    monkeypatch.setattr("google.genai.Client",FakeClient)
    monkeypatch.setattr(api,"SessionLocal",TestingSession)
    monkeypatch.setenv("GEMINI_API_KEY","test-only-not-a-real-key")
    return captured


def knowledge_snapshot(*, include_telemetry=True):
    tables = [Source, Memory, Decision, AuditEvent, Dependency, EntityAlias]
    if include_telemetry:
        tables.append(Telemetry)
    with TestingSession() as db:
        return {
            model.__name__: db.execute(
                select(model.__table__).order_by(model.__table__.primary_key.columns.values()[0])
            ).all()
            for model in tables
        }


@pytest.mark.parametrize("statement", [
    "Server A uses Python 3.12 effective 2026-13-01",
    "Server A uses Python 3.12 effective 2028-02-29 until 2026-02-29",
    "Server A does not use Python 3.10",
    "Server A doesn\u2019t use Python 3.10",
    "Server A no longer uses Python 3.10",
])
def test_ingest_rejects_invalid_input_before_gemini(monkeypatch, statement):
    assert post(valid_from="2026-01-01").status_code == 200
    row = {"subject": "Server A", "predicate": "Python version", "value": "3.12"}
    captured = install_fake_genai(monkeypatch, SimpleNamespace(parsed=[row]))
    before = knowledge_snapshot()

    response = client.post("/ingest", json={
        "text": statement, "context": "Production", "source_id": "invalid:source",
        "valid_from": "2026-12-01",
    })

    assert response.status_code == 422
    assert captured == {}
    assert knowledge_snapshot() == before


def test_ingest_validates_entire_gemini_batch_before_writing(monkeypatch):
    assert post(valid_from="2026-01-01").status_code == 200
    row = {"subject": "Server A", "predicate": "Python version", "value": "3.12"}
    invalid = {**row, "valid_from": "2026-12-02", "valid_until": "2026-12-01"}
    install_fake_genai(monkeypatch, SimpleNamespace(parsed=[row, invalid]))
    before = knowledge_snapshot(include_telemetry=False)

    response = client.post("/ingest", json={
        "text": "Server A uses Python 3.12", "context": "Production",
        "source_id": "invalid:batch",
    })

    assert response.status_code == 422
    assert knowledge_snapshot(include_telemetry=False) == before


@pytest.mark.parametrize("provider", ["deterministic", "gemini"])
def test_ingest_preserves_valid_date_conflict_and_context(monkeypatch, provider):
    assert post(valid_from="2026-01-01").status_code == 200
    if provider == "gemini":
        row = {"subject": "Server A", "predicate": "Python version", "value": "3.12"}
        install_fake_genai(monkeypatch, SimpleNamespace(parsed=[row]))

    def ingest_in_context(context, suffix):
        response = client.post("/ingest", json={
            "text": f"Server A uses Python 3.12{suffix}", "context": context,
            "source_id": f"report:{context}",
        })
        assert response.status_code == 200
        assert response.json()["extraction_mode"] == provider
        return response.json()

    staging = ingest_in_context("Staging", "")
    assert staging["decision"] == "COEXIST"
    assert staging["memory"]["valid_from"] is None
    production = ingest_in_context("Production", " effective 2028-02-29")
    assert production["decision"] == "DISPUTE"
    assert production["memory"]["valid_from"] == "2028-02-29"

    # Exercise deterministic retrieval of the resulting context-separated evidence.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    for context, values in (("Production", {"3.10", "3.12"}), ("Staging", {"3.12"})):
        result = client.get("/query", params={
            "q": "Server A Python version", "as_of": "2028-03-01", "context": context,
        }).json()
        assert {m["context"] for m in result["memories"]} == {context}
        assert {m["value"] for m in result["memories"]} == values


def test_negation_markers_do_not_match_substrings():
    response = client.post("/ingest", json={
        "text": "Server A uses Python 3.12 with notebook and nevermore packages",
    })
    assert response.status_code == 200


def latest_telemetry():
    with TestingSession() as db:
        return db.scalar(select(Telemetry).order_by(Telemetry.created_at.desc()))


def test_gemini_multi_fact_extraction_records_actual_usage_and_timeout(monkeypatch):
    rows=[{"subject":"Server A","predicate":"Python version","value":"3.12","context":"Production","event_type":"assertion","valid_from":"2026-12-01"},{"subject":"Application B","predicate":"requires Python","value":"3.12","context":"Production","event_type":"assertion"}]
    usage=SimpleNamespace(prompt_token_count=31,candidates_token_count=19,total_token_count=50)
    captured=install_fake_genai(monkeypatch,SimpleNamespace(text=json.dumps(rows),parsed=None,usage_metadata=usage))
    result,mode=api.gemini_extract("Server and app notes","Production",None)
    assert mode=="gemini" and len(result)==2
    tel=latest_telemetry()
    assert tel.success and tel.input_tokens==31 and tel.output_tokens==19 and tel.total_tokens==50
    assert tel.duration_ms>0 and captured["client"]["http_options"].timeout==10_000


@pytest.mark.parametrize(("body","category"),[("not json","invalid_json"),("{}","invalid_output"),("[]","empty_output"),("[{}]","invalid_output"),("[{\"subject\":\"A\",\"predicate\":\"p\",\"value\":\"v\",\"valid_from\":\"2026-13-01\"}]","invalid_output")])
def test_gemini_rejects_malformed_or_empty_structured_output(monkeypatch,body,category):
    install_fake_genai(monkeypatch,SimpleNamespace(text=body,parsed=None,usage_metadata=None))
    result,mode=api.gemini_extract("unstructured notes","General",None)
    assert result is None and mode==f"gemini_error:{category}"
    tel=latest_telemetry()
    assert tel is not None and not tel.success and tel.error_category==category


def test_gemini_timeout_is_recorded_without_exception_disclosure(monkeypatch):
    install_fake_genai(monkeypatch,error=TimeoutError("private provider details"))
    result,mode=api.gemini_extract("unstructured notes","General",None)
    assert result is None and mode=="gemini_error:timeout"
    tel=latest_telemetry()
    assert tel.error_category=="timeout" and tel.duration_ms>0
    assert "private" not in (tel.error_category or "")


@pytest.mark.parametrize(("status","category"),[(429,"quota"),(404,"model_unavailable")])
def test_gemini_quota_and_missing_model_errors_fall_back_deterministically(monkeypatch,status,category):
    class ProviderError(Exception): pass
    error=ProviderError("private provider response body")
    error.code=status
    install_fake_genai(monkeypatch,error=error)
    response=client.post("/ingest",json={"text":"Server A uses Python 3.12","context":"Production","source_id":"fallback:test"})
    assert response.status_code==200
    assert response.json()["extraction_mode"]=="deterministic_fallback"
    assert response.json()["memory"]["value"]=="3.12"
    telemetry=latest_telemetry()
    assert not telemetry.success and telemetry.error_category==category
    assert "private" not in telemetry.error_category


def test_gemini_answer_rejects_citations_outside_retrieved_evidence(monkeypatch):
    post(value="3.12",valid_from="2026-01-01")
    response=SimpleNamespace(text=json.dumps({"answer":"Server A uses 9.9","citations":["not-selected"]}),usage_metadata=None)
    install_fake_genai(monkeypatch,response)
    result=client.get("/query",params={"q":"Server A Python version","context":"Production"}).json()
    assert result["answer_mode"]=="deterministic"
    assert "9.9" not in result["answer"]
    assert "Server A" in result["answer"]


def test_gemini_answer_preserves_dispute_warning_and_selected_citations(monkeypatch):
    post(value="3.10",source_id="evidence:a",valid_from="2026-01-01")
    post(value="3.12",source_id="evidence:b",valid_from="2026-01-01")
    ids=[m["id"] for m in client.get("/memories").json()]
    response=SimpleNamespace(text=json.dumps({"answer":"The evidence contains two incompatible versions.","citations":ids}),usage_metadata=None)
    install_fake_genai(monkeypatch,response)
    result=client.get("/query",params={"q":"Server A Python version","context":"Production"}).json()
    assert "Warning: evidence is disputed" in result["answer"]
    assert all(memory_id in result["answer"] for memory_id in ids)


def test_evaluation_fixture_has_targeted_counts_and_independent_unique_cases():
    root=Path(__file__).resolve().parents[2]
    dataset=json.loads((root/"data"/"evaluation_dataset.json").read_text())
    sections=("cases","retrieval_cases","context_cases","dependency_cases")
    assert [len(dataset[name]) for name in sections]==[60,40,30,20]
    ids=[case["id"] for section in sections for case in dataset[section]]
    assert len(ids)==len(set(ids))
    assert len({case["domain"] for section in sections for case in dataset[section]})>=5
    assert set(case["expected"] for case in dataset["cases"])=={"ADD","REINFORCE","REPLACE","MODIFY","COEXIST","DISPUTE","REJECT"}
    duplicate=next(case for case in dataset["cases"] if case["scenario"]=="same_fact_duplicate")
    corroboration=next(case for case in dataset["cases"] if case["scenario"]=="independent_corroboration")
    assert duplicate["incoming_source_relation"]=="same_as_existing"
    assert corroboration["incoming_source_relation"]=="independent"
    builder=(root/"evaluation"/"build_dataset.py").read_text()
    assert "import app.main" not in builder and "from app.main" not in builder


def test_dependency_review_propagates_transitively_and_recovers_when_evidence_matches():
    # A depends on B, B depends on C; missing C evidence should flag both edges.
    client.post("/dependencies",json={"dependent_subject":"Application A","required_subject":"Application B","required_predicate":"health","required_value":"ok","context":"Production"})
    client.post("/dependencies",json={"dependent_subject":"Application B","required_subject":"Service C","required_predicate":"health","required_value":"ok","context":"Production"})
    def statuses(): return {d["dependent_subject"]:d["status"] for d in client.get("/dependencies").json()}
    assert set(statuses().values())=={"review"}
    post(subject="Service C",predicate="health",value="ok",context="Production",source_id="dep:good")
    assert statuses()["Application B"]=="active" and statuses()["Application A"]=="review"
    post(subject="Application B",predicate="health",value="ok",context="Production",source_id="dep:b-good")
    assert set(statuses().values())=={"active"}


def test_dependency_propagation_terminates_with_cycle_and_upstream_review():
    for dependent,required in (("Application A","Application B"),("Application B","Application A"),("Application C","Application A")):
        client.post("/dependencies",json={"dependent_subject":dependent,"required_subject":required,"required_predicate":"health","required_value":"ok","context":"Production"})
    rows=client.get("/dependencies").json()
    assert len(rows)==3 and all(row["status"]=="review" for row in rows)
    assert all("no failure is inferred" in row["explanation"] for row in rows)


def test_explicit_alias_normalizes_ingestion_conflict_and_retrieval():
    r=client.post("/aliases",json={"alias":"server-a.","canonical_subject":"Server A"})
    assert r.status_code==200 and r.json()["canonical_subject"]=="Server A"
    post(subject="Server A",value="3.12",source_id="alias:first")
    r=client.post("/memories/structured",json={"subject":"SERVER-A","predicate":"Python version","value":"3.12","context":"Production","source_id":"alias:second"})
    assert r.status_code==200 and r.json()["decision"]=="REINFORCE" and r.json()["memory"]["subject"]=="Server A"
    result=client.get("/query",params={"q":"SERVER-A Python version"}).json()
    assert result["memories"] and result["memories"][0]["subject"]=="Server A"


def test_unstructured_ingestion_resolves_registered_alias():
    client.post("/aliases",json={"alias":"Server Z","canonical_subject":"Canonical Server"})
    response=client.post("/ingest",json={"text":"Server Z uses Python 3.12","context":"Production","source_id":"alias:unstructured"})
    assert response.status_code==200 and response.json()["memory"]["subject"]=="Canonical Server"


def test_alias_conflict_is_rejected_and_unregistered_similar_names_stay_distinct():
    assert client.post("/aliases",json={"alias":"Postgres","canonical_subject":"PostgreSQL"}).status_code==200
    assert client.post("/aliases",json={"alias":"postgres!","canonical_subject":"Other DB"}).status_code==409
    post(subject="PostgreSQL",predicate="engine",value="v1",source_id="alias:pg")
    post(subject="Postgres Replica",predicate="engine",value="v2",source_id="alias:replica")
    rows=client.get("/memories").json()
    assert {m["subject"] for m in rows}=={"PostgreSQL","Postgres Replica"}


def test_deterministic_extraction_abstains_on_negation_and_missing_entity():
    assert api.deterministic_extract("Server A does not use Python 3.12")==[]
    assert api.deterministic_extract("uses Python 3.12") == []


def test_relative_next_weekday_uses_explicit_reference_date():
    rows=api.deterministic_extract("Server A will migrate to Python 3.12 next Monday",context="Production",reference_date="2026-12-07")
    assert rows and rows[0]["valid_from"]=="2026-12-14"
    assert api.deterministic_extract("Server A uses Python 3.12 next Monday")==[]
