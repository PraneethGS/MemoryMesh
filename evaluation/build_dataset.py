"""Build the hand-authored synthetic MemoryMesh fixture without importing application code.

Expected labels are assigned by the scenario definitions below, not by MemoryMesh.
"""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DOMAINS=[
    ("infrastructure","Server Atlas","Python version","3.10","3.12","Production","release ticket",.88),
    ("policy","Access Policy North","retention period","90 days","120 days","Governance","policy memo",.86),
    ("software","Service Cedar","runtime version","v1.8","v2.0","Production","change request",.92),
    ("inventory","Warehouse Delta","stock level","12 units","15 units","North region","inventory ledger",.84),
    ("organization","Team Meridian","manager","Riley Chen","Morgan Lee","HR record","signed HR record",.93),
    ("vendor","Vendor Summit","support tier","Standard","Premium","Contract","contract amendment",.91),
]

def fact(subject,predicate,value,context,reliability=.8,valid_from=None,valid_until=None,event_type="assertion",**extra):
    row={"subject":subject,"predicate":predicate,"value":value,"context":context,"source_reliability":reliability,"event_type":event_type}
    if valid_from is not None: row["valid_from"]=valid_from
    if valid_until is not None: row["valid_until"]=valid_until
    row.update(extra)
    return row

# 60 conflict scenarios: ten independently specified decisions for each of six domains.
actions=[]
for i,(domain,subject,predicate,old_value,new_value,context,source_type,reliability) in enumerate(DOMAINS):
    baseline=fact(subject,predicate,old_value,context,reliability,valid_from="2026-01-01")
    cases=[
        ("new_fact","ADD",[],fact(subject+" Annex",predicate,new_value,context,reliability)),
        ("same_fact_duplicate","REINFORCE",[baseline],fact(subject,predicate,old_value,context,reliability)),
        ("independent_corroboration","REINFORCE",[baseline],fact(subject,predicate,old_value,context,reliability)),
        ("explicit_update","REPLACE",[baseline],fact(subject,predicate,new_value,context,reliability+.02,valid_from="2026-03-01",event_type="upgrade")),
        ("explicit_correction","MODIFY",[baseline],fact(subject,predicate,new_value,context,reliability,valid_from="2026-03-01",explicit_correction=True)),
        ("different_context","COEXIST",[baseline],fact(subject,predicate,new_value,"Staging",reliability)),
        ("multi_valued_owner","COEXIST",[fact(subject,"owner","Team Red",context,reliability)],fact(subject,"owner","Team Blue",context,reliability)),
        ("comparable_conflict","DISPUTE",[fact(subject,predicate,old_value,context,.82,valid_from="2026-01-01")],fact(subject,predicate,new_value,context,.82,valid_from="2026-01-01")),
        ("weak_source_conflict","REJECT",[fact(subject,predicate,old_value,context,.92,valid_from="2026-01-01")],fact(subject,predicate,new_value,context,.1,valid_from="2026-01-01")),
        ("late_historical_arrival","COEXIST",[fact(subject,predicate,new_value,context,reliability,valid_from="2026-02-01")],fact(subject,predicate,old_value,context,reliability,valid_from="2026-01-01")),
    ]
    for name,expected,existing,incoming in cases:
        source_relation="same_as_existing" if name=="same_fact_duplicate" else "independent"
        actions.append({"id":f"action-{i+1}-{name}","domain":domain,"scenario":name,"existing":existing,"incoming":incoming,"incoming_source_relation":source_relation,"expected":expected})

# 40 temporal cases; each domain contributes boundaries, historical/current, gaps and future-only facts.
temporal=[]
for i,(domain,subject,predicate,old_value,new_value,context,_,_) in enumerate(DOMAINS[:5]):
    for name,as_of,expected,old_end,new_start in [
        ("historical_midpoint","2025-04-15",old_value,"2025-06-30","2025-07-01"),
        ("current_after_change","2025-09-01",new_value,"2025-06-30","2025-07-01"),
        ("inclusive_start_boundary","2025-01-01",old_value,"2025-06-30","2025-07-01"),
        ("inclusive_end_boundary","2025-06-30",old_value,"2025-06-30","2025-07-01"),
        ("before_first_validity","2024-12-31",None,"2025-06-30","2025-07-01"),
        ("new_state_start_boundary","2025-07-01",new_value,"2025-06-30","2025-07-01"),
        ("validity_gap","2025-06-30",None,"2025-06-29","2025-07-02"),
        ("future_only_before_effective","2025-06-01",None,None,"2025-07-01"),
    ]:
        memories=[]
        if name!="future_only_before_effective":
            memories.append({"subject":subject,"predicate":predicate,"value":old_value,"context":context,"status":"historical","valid_from":"2025-01-01","valid_until":old_end})
        memories.append({"subject":subject,"predicate":predicate,"value":new_value,"context":context,"status":"active","valid_from":new_start,"valid_until":None})
        temporal.append({"id":f"temporal-{i+1}-{name}","domain":domain,"scenario":name,"memories":memories,"query":f"What is the {predicate} for {subject}?","as_of":as_of,"context":context,"expected_value":expected})

# 30 context cases; same query terms are evaluated under different context constraints.
context_cases=[]
for i,(domain,subject,predicate,old_value,new_value,context,_,_) in enumerate(DOMAINS[:5]):
    contexts=[
        ("specific_beats_general","Production",[("General",old_value),("Production",new_value)],new_value),
        ("development_isolation","Development",[("Production",old_value),("Development",new_value)],new_value),
        ("general_fallback","Development",[("General",old_value)],old_value),
        ("no_cross_context_leak","Development",[("Production",new_value)],None),
        ("specific_beats_general_and_other","Development",[("General",old_value),("Production",old_value),("Development",new_value)],new_value),
        ("case_insensitive_context","production",[("Production",new_value)],new_value),
    ]
    for name,requested,values,expected in contexts:
        memories=[{"subject":subject,"predicate":predicate,"value":value,"context":ctx,"status":"active","valid_from":"2024-01-01","valid_until":None} for ctx,value in values]
        context_cases.append({"id":f"context-{i+1}-{name}","domain":domain,"scenario":name,"memories":memories,"query":f"What is the {predicate} for {subject}?","as_of":"2026-06-01","context":requested,"expected_value":expected})

# 20 direct dependency/provenance cases. No transitive compatibility inference is labeled as implemented.
dependency_cases=[]
for i,(domain,subject,predicate,old_value,new_value,context,source_type,reliability) in enumerate(DOMAINS[:5]):
    dependency_cases.extend([
        {"id":f"dep-{i+1}-incompatible","domain":domain,"scenario":"direct_incompatible_update","subject":subject,"predicate":predicate,"context":context,"required_value":old_value,"initial_value":old_value,"updated_value":new_value,"source_type":source_type,"source_reliability":reliability,"expected_status":"review"},
        {"id":f"dep-{i+1}-compatible","domain":domain,"scenario":"direct_compatible_evidence","subject":subject,"predicate":predicate,"context":context,"required_value":new_value,"initial_value":new_value,"updated_value":None,"source_type":source_type,"source_reliability":reliability,"expected_status":"active"},
        {"id":f"dep-{i+1}-cycle","domain":domain,"scenario":"cycle_safe_projection","subject":subject,"predicate":predicate,"context":context,"required_value":old_value,"initial_value":None,"updated_value":None,"source_type":source_type,"source_reliability":reliability,"expected_status":"active","cycle":True},
        {"id":f"dep-{i+1}-provenance","domain":domain,"scenario":"retrieval_provenance","subject":subject,"predicate":predicate,"context":context,"required_value":old_value,"initial_value":old_value,"updated_value":None,"source_type":source_type,"source_reliability":reliability,"expected_status":"active","check_provenance":True},
    ])

dataset={
    "dataset_origin":"Hand-authored synthetic scenarios authored independently of MemoryMesh implementation functions; no real company or user data.",
    "labeling":"Expected action/status/value labels are assigned in scenario definitions before system evaluation. Scenario construction code does not import the application.",
    "cases":actions,
    "retrieval_cases":temporal,
    "context_cases":context_cases,
    "dependency_cases":dependency_cases,
}
(ROOT/"data"/"evaluation_dataset.json").write_text(json.dumps(dataset,indent=2,ensure_ascii=False)+"\n")
print({"action_cases":len(actions),"temporal_cases":len(temporal),"context_cases":len(context_cases),"dependency_provenance_cases":len(dependency_cases)})
