"""Runs HermiT, checks consistency, prints inferences. Run: python ontology/run_reasoner.py"""
from owlready2 import *
w=World(); o=w.get_ontology("file://ontology/helpdesk.owl").load()
with o: sync_reasoner_hermit(w, infer_property_values=True)   # raises error if inconsistent
print("\n== Ontology is CONSISTENT. Inferred results ==")
skip={"Thing","Ticket"}
for t in sorted(o.Ticket.instances(), key=lambda x:x.name):
    cls=sorted(c.name for c in t.INDIRECT_is_a if hasattr(c,"name") and c.name not in skip)
    print(f"{t.name:20} team={[x.name for x in t.assignedTo]}  mayInvolve={sorted(x.name for x in t.mayInvolveTeam)}\n{'':20} classes={cls}")
print("\nCriticalService:", sorted(s.name for s in o.CriticalService.instances()))
print("HighPriority   :", sorted(s.name for s in o.HighPriorityTicket.instances()))
