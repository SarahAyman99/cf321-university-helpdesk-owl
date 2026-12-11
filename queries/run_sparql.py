from owlready2 import *
import io, contextlib
w=World(); o=w.get_ontology("file://ontology/helpdesk.owl").load()
with o, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    sync_reasoner_hermit(w, infer_property_values=True)
q="""PREFIX : <http://example.org/helpdesk#>
SELECT ?t ?team WHERE { ?t :assignedTo ?team }"""
for t,team in w.sparql(q): print(t.name,"->",team.name)
