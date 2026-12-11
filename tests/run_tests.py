"""Automated test cases (input / expected / actual). Run: python tests/run_tests.py"""
from owlready2 import *
import io, contextlib
def load():
    w=World(); o=w.get_ontology("file://ontology/helpdesk.owl").load(); return w,o
def reason(w,o):
    with o, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        sync_reasoner_hermit(w, infer_property_values=True)
rows=[]
def check(i,d,e,a): rows.append((i,d,e,a,"PASS" if e==a else "FAIL"))
nm=lambda xs: sorted(x.name for x in xs)
is_=lambda o,t,c: getattr(o,c) in t.INDIRECT_is_a

w,o=load(); reason(w,o)
check("TC1","T1 affects LMS; LMS supportedBy ApplicationsTeam -> assignedTo",["ApplicationsTeam"],nm(o.T1_LMS_Login.assignedTo))
check("TC2","T1 is LoginProblem -> inferred AccessProblem",True,is_(o,o.T1_LMS_Login,"AccessProblem"))
check("TC3","T3 (SIS level5, sev4) Urgent; T1 (LMS level4, sev2) Critical but not Urgent",(True,True,False),
      (is_(o,o.T3_FinalSchedule,"UrgentTicket"),is_(o,o.T1_LMS_Login,"CriticalTicket"),is_(o,o.T1_LMS_Login,"UrgentTicket")))
check("TC4","T3 reported in FinalExams on SIS -> FinalsCritical; T7 (regular) -> not",(True,False),
      (is_(o,o.T3_FinalSchedule,"FinalsCriticalTicket"),is_(o,o.T7_SISApp_Crash,"HighPriorityTicket")))
check("TC5","T5 paper attendance -> ManualProcess + AcademicAffairsOffice",(True,["AcademicAffairsOffice"]),
      (is_(o,o.T5_AttendanceSheet,"ManualProcessTicket"),nm(o.T5_AttendanceSheet.assignedTo)))
check("TC6","T1 LMS->SSO->CampusNetwork (transitive): teams that may be involved",["IdentityTeam","NetworkTeam"],nm(o.T1_LMS_Login.mayInvolveTeam))
check("TC7","Instructor ticket T4 on critical service -> InstructorCritical",True,is_(o,o.T4_GradesUpload,"InstructorCriticalTicket"))

w,o=load(); o.CampusNetwork.isDown=True; reason(w,o)
check("TC8","CHANGE: CampusNetwork isDown=true -> affected services",
      ["LMS","SIS_MobileApp","SIS_Portal","SSO","UniversityEmail","WiFi"],nm(o.AffectedService.instances()))
check("TC9","  ...T1 becomes OutageRelated+HighPriority; paper attendance T5 unaffected",(True,True,False),
      (is_(o,o.T1_LMS_Login,"OutageRelatedTicket"),is_(o,o.T1_LMS_Login,"HighPriorityTicket"),is_(o,o.T5_AttendanceSheet,"OutageRelatedTicket")))
w,o=load(); o.T1_LMS_Login.affectsService=[o.WiFi]; reason(w,o)
check("TC10","CHANGE: T1 service LMS->WiFi -> assignedTo",["NetworkTeam"],nm(o.T1_LMS_Login.assignedTo))
w,o=load(); o.ApplicationsTeam.unavailable=True; reason(w,o)
check("TC11","CHANGE: ApplicationsTeam unavailable -> T1 Escalated, escalationTeam",(True,["ITServiceDesk"]),
      (is_(o,o.T1_LMS_Login,"EscalatedTicket"),nm(o.T1_LMS_Login.escalationTeam)))
w,o=load(); o.T3_FinalSchedule.reportedIn=[o.RegularPeriod]; reason(w,o)
check("TC12","CHANGE: T3 period Final->Regular -> no longer FinalsCritical (still Urgent)",(False,True),
      (is_(o,o.T3_FinalSchedule,"FinalsCriticalTicket"),is_(o,o.T3_FinalSchedule,"UrgentTicket")))
w,o=load(); o.T1_LMS_Login.reportedBy=[o.Dr_Hala]; reason(w,o)
check("TC13","CHANGE: T1 reporter Student->Instructor -> HighPriority",True,is_(o,o.T1_LMS_Login,"HighPriorityTicket"))
w,o=load()
with o: b=o.Service("Broken"); b.is_a.append(o.SupportTeam)
try: reason(w,o); r="consistent"
except OwlReadyInconsistentOntologyError: r="inconsistent"
check("TC14","Individual both Service and SupportTeam (disjoint)","inconsistent",r)

print(f"{'ID':5}|Res | Description | Expected | Actual")
for r in rows: print(f"{r[0]:5}|{r[4]} | {r[1]} | {r[2]} | {r[3]}")
print(f"\n{sum(r[4]=='PASS' for r in rows)}/{len(rows)} passed")
