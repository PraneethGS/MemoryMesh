from __future__ import annotations
import csv, json, math, os, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT=Path(__file__).resolve().parents[1]
# Empty values shadow inherited credentials and backend/.env (override=False).
os.environ["GEMINI_API_KEY"]=""
os.environ["GOOGLE_API_KEY"]=""
os.environ["DATABASE_URL"]="sqlite://"
sys.path.insert(0,str(ROOT/"backend"))
from app.database import Base, Memory, Source, Decision, Dependency, utcnow
from app.main import ingest_fact, run_query, refresh_dependency_status

DATA=json.loads((ROOT/"data/evaluation_dataset.json").read_text())
REPETITIONS=5

def fresh():
    eng=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(eng)
    return eng,sessionmaker(bind=eng,autoflush=False,expire_on_commit=False)()

def pct(values,p):
    if not values:return None
    ordered=sorted(values); position=(len(ordered)-1)*p; low=math.floor(position); high=math.ceil(position)
    value=ordered[low] if low==high else ordered[low]*(high-position)+ordered[high]*(position-low)
    return round(value,3)

def classification(expected,predicted):
    labels=sorted(set(expected)|set(predicted)); per={}; matrix={label:{pred:0 for pred in labels} for label in labels}
    for truth,guess in zip(expected,predicted): matrix[truth][guess]+=1
    for label in labels:
        tp=matrix[label][label]; fp=sum(matrix[other][label] for other in labels if other!=label); fn=sum(matrix[label][other] for other in labels if other!=label)
        per[label]={"precision":round(tp/(tp+fp),3) if tp+fp else 0,"recall":round(tp/(tp+fn),3) if tp+fn else 0,"f1":round(2*tp/(2*tp+fp+fn),3) if 2*tp+fp+fn else 0,"support":sum(value==label for value in expected)}
    n=len(expected)
    return {"accuracy":round(sum(a==b for a,b in zip(expected,predicted))/n,3) if n else None,
            "macro_precision":round(sum(x["precision"] for x in per.values())/len(per),3) if per else None,
            "macro_recall":round(sum(x["recall"] for x in per.values())/len(per),3) if per else None,
            "macro_f1":round(sum(x["f1"] for x in per.values())/len(per),3) if per else None,
            "per_class":per,"confusion_matrix":matrix,"sample_count":n}

def legacy_action(case):
    incoming=case["incoming"]; existing=case["existing"]
    if not existing:return "ADD"
    same=[m for m in existing if m["subject"].lower()==incoming["subject"].lower() and m["predicate"].lower()==incoming["predicate"].lower()]
    if not same:return "ADD"
    if any(m["value"].lower()==incoming["value"].lower() for m in same):return "REINFORCE"
    return "REPLACE"  # No context, validity, source, correction or dispute modeling.

def lexical_choice(memories,query,as_of=None,context=None,aware=False):
    terms=set(query.lower().replace("?","").split())
    def score(memory):
        words=set((memory["subject"]+" "+memory["predicate"]+" "+memory["value"]+" "+memory.get("context","General")).lower().split())
        return len(terms&words)/max(1,len(terms))
    ranked=sorted(enumerate(memories),key=lambda pair:(-score(pair[1]),pair[0]))
    if aware:
        eligible=[]
        for index,memory in ranked:
            date_ok=(not as_of or (not memory.get("valid_from") or memory["valid_from"]<=as_of) and (not memory.get("valid_until") or memory["valid_until"]>=as_of))
            context_ok=(not context or memory.get("context","General").lower() in (context.lower(),"general"))
            status_ok=memory.get("status") not in ("rejected",)
            if date_ok and context_ok and status_ok: eligible.append((index,memory))
        if context and any(m.get("context","General").lower()==context.lower() for _,m in eligible):
            eligible=[(idx,m) for idx,m in eligible if m.get("context","General").lower()==context.lower()]
        ranked=eligible
    if not ranked:return None,None
    return ranked[0][1]["value"],ranked[0][1]

def seed_memories(db,memories,case_id):
    for index,memory in enumerate(memories):
        source_id=f"fixture:{case_id}:{index}"
        db.add(Source(id=source_id,name=source_id,source_type="synthetic fixture",reliability=.8,synthetic=True))
        db.flush()
        db.add(Memory(id=f"{case_id}:{index}",subject=memory["subject"],predicate=memory["predicate"],value=memory["value"],original_text=f"Synthetic labeled memory {case_id}",context=memory.get("context","General"),source_id=source_id,source_type="synthetic fixture",source_reliability=.8,confidence=.8,valid_from=memory.get("valid_from"),valid_until=memory.get("valid_until"),recorded_at=utcnow(),last_updated=utcnow(),status=memory.get("status","active"),version=index+1,explanation="Synthetic evaluation fixture",event_type="assertion",supporting_sources=[source_id]))
    db.commit()

def evaluate_retrieval(case,family,case_row,retrieval_durations):
    engine,db=fresh()
    try:
        seed_memories(db,case["memories"],case["id"])
        # One unrecorded warm-up; repeated production calls use the identical query and fixture.
        run_query(case["query"],case.get("as_of"),case.get("context"),db)
        timings=[]; result=None
        for _ in range(REPETITIONS):
            start=time.perf_counter(); result=run_query(case["query"],case.get("as_of"),case.get("context"),db); timings.append((time.perf_counter()-start)*1000)
        retrieval_durations.extend(timings)
        actual=result["memories"][0]["value"] if result["memories"] else None
        eligible_baseline,chosen_aware=lexical_choice(case["memories"],case["query"],case.get("as_of"),case.get("context"),aware=True)
        naive,chosen_naive=lexical_choice(case["memories"],case["query"])
        expected=case["expected_value"]
        is_stale=lambda m: bool(m and case.get("as_of") and ((m.get("valid_from") and m["valid_from"]>case["as_of"]) or (m.get("valid_until") and m["valid_until"]<case["as_of"])))
        production_stale=any(is_stale(memory) for memory in result["memories"])
        row={"case_id":case["id"],"family":family,"domain":case.get("domain"),"expected":expected,"memorymesh":actual,"lexical_baseline":naive,"time_context_lexical_baseline":eligible_baseline,"production_correct":actual==expected,"baseline_correct":naive==expected,"aware_baseline_correct":eligible_baseline==expected,"production_stale":production_stale,"baseline_stale":is_stale(chosen_naive),"aware_baseline_stale":is_stale(chosen_aware),"retrieval_median_ms":pct(timings,.5),"retrieval_p95_ms":pct(timings,.95),"answer_mode":result["answer_mode"]}
        case_row.append(row)
        return row
    finally:
        db.close();engine.dispose()

def evaluate_action(case,case_row):
    predicted=None; durations=[]
    for run in range(REPETITIONS+1):
        engine,db=fresh()
        try:
            for index,old in enumerate(case["existing"]):
                fact={key:value for key,value in old.items() if key!="source_reliability"}
                ingest_fact(db,fact,f"eval:{case['id']}:old:{index}","synthetic fixture",old.get("source_reliability",.8),"Synthetic labeled fixture",synthetic=True)
            incoming=dict(case["incoming"]); reliability=incoming.pop("source_reliability",.8); explicit=incoming.pop("explicit_correction",False)
            source_id=f"eval:{case['id']}:old:0" if case.get("incoming_source_relation")=="same_as_existing" and case["existing"] else f"eval:{case['id']}:incoming"; started=time.perf_counter()
            _,_,action=ingest_fact(db,incoming,source_id,"synthetic fixture",reliability,"Synthetic labeled fixture",explicit_correction=explicit,synthetic=True)
            duration=(time.perf_counter()-started)*1000; db.commit()
            if run==0: continue
            predicted=action; durations.append(duration)
        finally: db.close();engine.dispose()
    row={"case_id":case["id"],"family":"conflict_action","domain":case.get("domain"),"expected":case["expected"],"memorymesh":predicted,"lexical_baseline":legacy_action(case),"production_correct":predicted==case["expected"],"baseline_correct":legacy_action(case)==case["expected"],"decision_median_ms":pct(durations,.5),"decision_p95_ms":pct(durations,.95)}
    case_row.append(row);return row,durations

def evaluate_dependency(case,case_row):
    engine,db=fresh()
    try:
        dependent=f"Application {case['id']}"
        first=Dependency(id=f"{case['id']}:dep1",dependent_subject=dependent,required_subject=case["subject"],required_predicate=case["predicate"],required_value=case["required_value"],context=case["context"],status="active",explanation="Fixture")
        db.add(first)
        if case.get("cycle"):
            db.add(Dependency(id=f"{case['id']}:dep2",dependent_subject=case["subject"],required_subject=dependent,required_predicate="uses",required_value="active",context=case["context"],status="active",explanation="Fixture cycle"))
        db.commit()
        if case.get("initial_value"):
            ingest_fact(db,{"subject":case["subject"],"predicate":case["predicate"],"value":case["initial_value"],"context":case["context"],"valid_from":"2026-01-01"},f"eval:{case['id']}:source0",case["source_type"],case["source_reliability"],"Synthetic dependency fixture",synthetic=True)
        if case.get("updated_value"):
            ingest_fact(db,{"subject":case["subject"],"predicate":case["predicate"],"value":case["updated_value"],"context":case["context"],"valid_from":"2026-02-01","event_type":"upgrade"},f"eval:{case['id']}:source1",case["source_type"],min(1,case["source_reliability"]+.03),"Synthetic dependency update",synthetic=True)
        if case["scenario"]=="direct_compatible_evidence":
            refresh_dependency_status(db,first)
        db.commit()
        actual_status=db.get(Dependency,first.id).status
        graph_edges=0; provenance_ok=None
        if case.get("cycle"):
            graph=api_graph(db);graph_edges=sum(edge["label"]=="DEPENDS_ON" for edge in graph["edges"])
        if case.get("check_provenance"):
            result=run_query(f"{case['subject']} {case['predicate']}","2026-06-01",case["context"],db)
            if result["memories"]:
                memory=result["memories"][0]
                supporting_ids={source["id"] for source in memory["supporting_sources"] if isinstance(source,dict) and source.get("id")}
                provenance_ok=bool(memory["source_id"] and memory["source_id"] in supporting_ids)
            else: provenance_ok=False
        row={"case_id":case["id"],"family":"dependency_provenance","domain":case.get("domain"),"expected":case["expected_status"],"memorymesh":actual_status,"production_correct":actual_status==case["expected_status"],"graph_dependency_edges":graph_edges,"provenance_ok":provenance_ok}
        case_row.append(row);return row
    finally:db.close();engine.dispose()

def api_graph(db):
    # Exercise the exact production graph projection with its default-size page.
    return graph(limit=200,offset=0,db=db)

# Imported under a distinct alias so the evaluator does not reimplement graph projection.
from app.main import graph

def main():
    rows=[]; decision_durations=[]; retrieval_durations=[]
    action_rows=[]
    for case in DATA["cases"]:
        row,durations=evaluate_action(case,rows);action_rows.append(row);decision_durations.extend(durations)
    temporal=[evaluate_retrieval(case,"temporal_retrieval",rows,retrieval_durations) for case in DATA["retrieval_cases"]]
    contexts=[evaluate_retrieval(case,"context_retrieval",rows,retrieval_durations) for case in DATA["context_cases"]]
    dependencies=[evaluate_dependency(case,rows) for case in DATA["dependency_cases"]]
    temporal_expected=[c["expected_value"] for c in DATA["retrieval_cases"]]
    temporal_actual=[next(r["memorymesh"] for r in temporal if r["case_id"]==c["id"]) for c in DATA["retrieval_cases"]]
    context_expected=[c["expected_value"] for c in DATA["context_cases"]]
    context_actual=[next(r["memorymesh"] for r in contexts if r["case_id"]==c["id"]) for c in DATA["context_cases"]]
    dep_expected=[c["expected_status"] for c in DATA["dependency_cases"]]; dep_actual=[r["memorymesh"] for r in dependencies]
    all_retrieval=temporal+contexts
    nonempty=[r for r in all_retrieval if r["expected"] is not None]
    out={"status":"measured","generated_at":datetime.now(timezone.utc).isoformat(),
         "dataset":{"origin":DATA["dataset_origin"],"labeling":DATA["labeling"],"conflict_samples":len(action_rows),"temporal_samples":len(temporal),"context_samples":len(contexts),"dependency_provenance_samples":len(dependencies),"domains":sorted({case["domain"] for section in ("cases","retrieval_cases","context_cases","dependency_cases") for case in DATA[section]})},
         "protocol":{"warmups_per_case":1,"measured_repetitions_per_case":REPETITIONS,"provider_calls":0,"timings":"Local in-process CPU measurements; decision timer excludes fixture construction; retrieval timer includes production ranking and result construction."},
         "metrics":{"conflict_action":{"memorymesh":classification([c["expected"] for c in DATA["cases"]],[r["memorymesh"] for r in action_rows]),"lexical_baseline":classification([c["expected"] for c in DATA["cases"]],[r["lexical_baseline"] for r in action_rows])},
                   "temporal_retrieval":{"memorymesh_accuracy":round(sum(r["production_correct"] for r in temporal)/len(temporal),3),"lexical_baseline_accuracy":round(sum(r["baseline_correct"] for r in temporal)/len(temporal),3),"time_context_aware_lexical_baseline_accuracy":round(sum(r["aware_baseline_correct"] for r in temporal)/len(temporal),3),"sample_count":len(temporal)},
                   "context_retrieval":{"memorymesh_accuracy":round(sum(r["production_correct"] for r in contexts)/len(contexts),3),"lexical_baseline_accuracy":round(sum(r["baseline_correct"] for r in contexts)/len(contexts),3),"time_context_aware_lexical_baseline_accuracy":round(sum(r["aware_baseline_correct"] for r in contexts)/len(contexts),3),"sample_count":len(contexts)},
                   "stale_memory_retrieval_rate":{"memorymesh":round(sum(r["production_stale"] for r in nonempty)/len(nonempty),3) if nonempty else None,"lexical_baseline":round(sum(r["baseline_stale"] for r in nonempty)/len(nonempty),3) if nonempty else None,"time_context_aware_lexical_baseline":round(sum(r["aware_baseline_stale"] for r in nonempty)/len(nonempty),3) if nonempty else None,"nonempty_temporal_context_cases":len(nonempty),"definition":"Share of nonempty expected retrieval cases where the selected claim falls outside its valid interval at as_of. A wrong but still-valid value is a retrieval error, not counted as stale."},
                   "dependency_status":{"memorymesh":classification(dep_expected,dep_actual),"cycle_projection_cases":sum(bool(c.get("cycle")) for c in DATA["dependency_cases"]),"cycle_dependency_edges_observed":sum(r["graph_dependency_edges"] for r in dependencies)},
                   "provenance":{"cases":sum(r["provenance_ok"] is not None for r in dependencies),"retrieved_claims_with_source_trace":sum(bool(r["provenance_ok"]) for r in dependencies if r["provenance_ok"] is not None)},
                   "decision_latency_ms":{"median":pct(decision_durations,.5),"p95":pct(decision_durations,.95),"sample_count":len(decision_durations)},
                   "retrieval_latency_ms":{"median":pct(retrieval_durations,.5),"p95":pct(retrieval_durations,.95),"case_count":len(all_retrieval),"measured_calls":len(retrieval_durations),"aggregation":"Pooled across raw measured retrieval calls; per-case median and p95 remain in per_case.csv."}},
         "limitations":["All records are synthetic and hand-authored; results are not estimates of production performance or generalization.","The lexical baselines are deliberately simple and receive the same memories, query, as-of date, and context; the fully naive baseline ignores temporal/context constraints, while the aware baseline uses direct hard filters and lexical overlap.","Action labels encode explicit scenario semantics and are not human-adjudicated real-world outcomes.","Dependency metrics cover direct relationships, a graph cycle projection and provenance traceability; transitive review propagation is covered by backend regression tests but is not scored by this direct-dependency fixture.","Deterministic extraction and Gemini are not evaluated here; provider calls are forcibly disabled.","Confidence remains a heuristic and is not calibrated."]}
    out_path=ROOT/"evaluation"/"results"/"latest.json";out_path.parent.mkdir(parents=True,exist_ok=True);out_path.write_text(json.dumps(out,indent=2)+"\n")
    csv_path=ROOT/"evaluation"/"results"/"per_case.csv"
    keys=sorted({key for row in rows for key in row})
    with csv_path.open("w",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=keys);writer.writeheader();writer.writerows(rows)
    print(json.dumps(out,indent=2))
    print(f"Per-case results: {csv_path}")

if __name__=="__main__":main()
